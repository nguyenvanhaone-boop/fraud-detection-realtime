"""Build the ML-02 temporal split manifest and train-only preprocessor."""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]
ML_SRC = PROJECT_ROOT / "ml" / "src"
if str(ML_SRC) not in sys.path:
    sys.path.insert(0, str(ML_SRC))

from fraud_ml import (  # noqa: E402
    ALL_SPLITS,
    PRIMARY_SPLITS,
    SAFE_RAW_FEATURE_COLUMNS,
    STRESS_SPLIT,
    TRAIN_SPLIT,
    StreamingPreprocessor,
    TemporalSplitPlan,
    assign_temporal_split,
    build_stateless_features,
    derive_temporal_split_plan,
    iter_paysim_csv,
)


DEFAULT_DATA_PATH = (
    PROJECT_ROOT / "data" / "raw" / "PS_20174392719_1491204439457_log.csv"
)
DEFAULT_MANIFEST_PATH = PROJECT_ROOT / "ml" / "config" / "temporal_split_v1.json"
DEFAULT_PREPROCESSOR_PATH = PROJECT_ROOT / "ml" / "config" / "preprocessor_v1.json"
DEFAULT_REPORT_PATH = (
    PROJECT_ROOT / "ml" / "reports" / "ml02_temporal_preprocessing.md"
)
READ_COLUMNS = (*SAFE_RAW_FEATURE_COLUMNS, "isFraud")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Prepare leakage-safe PaySim temporal splits and preprocessing."
    )
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA_PATH)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST_PATH)
    parser.add_argument("--preprocessor", type=Path, default=DEFAULT_PREPROCESSOR_PATH)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT_PATH)
    parser.add_argument("--chunk-size", type=int, default=250_000)
    parser.add_argument("--train-ratio", type=float, default=0.70)
    parser.add_argument("--validation-ratio", type=float, default=0.15)
    parser.add_argument(
        "--normal-end-step",
        type=int,
        default=None,
        help="Override the last step used for primary evaluation.",
    )
    return parser.parse_args()


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def validate_label(label: pd.Series) -> pd.Series:
    numeric = pd.to_numeric(label, errors="coerce")
    if numeric.isna().any() or not np.isfinite(numeric.to_numpy(dtype=float)).all():
        raise ValueError("isFraud must contain finite binary values")
    invalid = sorted(set(numeric.unique()) - {0, 1})
    if invalid:
        raise ValueError(f"isFraud contains non-binary values: {invalid}")
    return numeric.astype("int8")


def markdown_table(headers: list[str], rows: list[list[object]]) -> str:
    lines = [
        "| " + " | ".join(headers) + " |",
        "|" + "|".join("---" for _ in headers) + "|",
    ]
    lines.extend("| " + " | ".join(str(cell) for cell in row) + " |" for row in rows)
    return "\n".join(lines)


def write_json(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def empty_split_stats() -> dict[str, object]:
    return {
        "rows": 0,
        "fraud": 0,
        "type_rows": Counter(),
        "type_fraud": Counter(),
    }


def collect_step_counts(
    data_path: Path, *, chunk_size: int
) -> tuple[Counter, Counter]:
    step_rows: Counter = Counter()
    step_fraud: Counter = Counter()
    for chunk in iter_paysim_csv(
        data_path, columns=READ_COLUMNS, chunk_size=chunk_size
    ):
        build_stateless_features(chunk)
        label = validate_label(chunk["isFraud"])
        step = pd.to_numeric(chunk["step"], errors="raise").astype("int64")
        step_rows.update(
            {int(key): int(value) for key, value in step.value_counts().items()}
        )
        step_fraud.update(
            {
                int(key): int(value)
                for key, value in step[label.eq(1)].value_counts().items()
            }
        )
    return step_rows, step_fraud


def fit_and_summarize(
    data_path: Path,
    *,
    chunk_size: int,
    plan: TemporalSplitPlan,
) -> tuple[StreamingPreprocessor, dict[str, dict[str, object]]]:
    preprocessor = StreamingPreprocessor()
    stats = {split: empty_split_stats() for split in ALL_SPLITS}

    for chunk in iter_paysim_csv(
        data_path, columns=READ_COLUMNS, chunk_size=chunk_size
    ):
        label = validate_label(chunk["isFraud"])
        assignments = assign_temporal_split(chunk["step"], plan)
        for split_name in [item.name for item in plan.ranges()]:
            mask = assignments.eq(split_name)
            if not mask.any():
                continue
            split_frame = chunk.loc[mask]
            split_label = label.loc[mask]
            split_stats = stats[split_name]
            split_stats["rows"] = int(split_stats["rows"]) + len(split_frame)
            split_stats["fraud"] = int(split_stats["fraud"]) + int(
                split_label.sum()
            )
            split_stats["type_rows"].update(
                {
                    str(key): int(value)
                    for key, value in split_frame["type"].value_counts().items()
                }
            )
            split_stats["type_fraud"].update(
                {
                    str(key): int(value)
                    for key, value in split_frame.loc[
                        split_label.eq(1), "type"
                    ].value_counts().items()
                }
            )
            if split_name == TRAIN_SPLIT:
                preprocessor.partial_fit(split_frame.loc[:, list(SAFE_RAW_FEATURE_COLUMNS)])

    preprocessor.finalize()
    if preprocessor.fitted_row_count != int(stats[TRAIN_SPLIT]["rows"]):
        raise RuntimeError("preprocessor row count does not match train split")
    return preprocessor, stats


def serializable_stats(
    stats: dict[str, dict[str, object]], *, normal_rows: int
) -> dict[str, object]:
    result: dict[str, object] = {}
    for split_name, values in stats.items():
        rows = int(values["rows"])
        fraud = int(values["fraud"])
        if rows == 0 and split_name == STRESS_SPLIT:
            continue
        result[split_name] = {
            "rows": rows,
            "row_ratio_of_primary": rows / normal_rows if split_name != STRESS_SPLIT else None,
            "fraud": fraud,
            "fraud_rate": fraud / rows if rows else 0.0,
            "type_rows": dict(sorted(values["type_rows"].items())),
            "type_fraud": dict(sorted(values["type_fraud"].items())),
        }
    return result


def validate_primary_split_stats(stats: dict[str, dict[str, object]]) -> None:
    """Fail closed when a primary evaluation split lacks either class."""

    for split_name in PRIMARY_SPLITS:
        rows = int(stats[split_name]["rows"])
        fraud = int(stats[split_name]["fraud"])
        if not 0 < fraud < rows:
            raise ValueError(
                f"{split_name} must contain both fraud and legitimate rows; "
                f"received rows={rows}, fraud={fraud}"
            )


def build_report(
    *,
    data_path: Path,
    dataset_hash: str,
    plan: TemporalSplitPlan,
    stats: dict[str, object],
    preprocessor: StreamingPreprocessor,
    chunk_size: int,
    manifest_path: Path,
    preprocessor_path: Path,
) -> str:
    split_rows = []
    for step_range in plan.ranges():
        values = stats[step_range.name]
        row_ratio = values["row_ratio_of_primary"]
        ratio_text = "stress riêng" if row_ratio is None else f"{100 * row_ratio:.4f}%"
        split_rows.append(
            [
                step_range.name,
                f"{step_range.start}–{step_range.end}",
                f"{values['rows']:,}",
                ratio_text,
                f"{values['fraud']:,}",
                f"{100 * values['fraud_rate']:.6f}%",
            ]
        )

    transaction_types = sorted(
        {
            transaction_type
            for values in stats.values()
            for transaction_type in values["type_rows"]
        }
    )
    type_rows = []
    for transaction_type in transaction_types:
        row = [transaction_type]
        for step_range in plan.ranges():
            values = stats[step_range.name]
            count = int(values["type_rows"].get(transaction_type, 0))
            fraud = int(values["type_fraud"].get(transaction_type, 0))
            row.append(f"{count:,} / {fraud:,}")
        type_rows.append(row)

    ranges = list(plan.ranges())
    headers = ["Type", *(item.name for item in ranges)]
    feature_names = ", ".join(f"`{name}`" for name in preprocessor.feature_names_out())
    target_ratio_text = ", ".join(
        f"{name} {100 * ratio:.2f}%"
        for name, ratio in zip(PRIMARY_SPLITS, plan.target_ratios, strict=True)
    )

    def display_path(path: Path) -> str:
        resolved = path.resolve()
        try:
            return resolved.relative_to(PROJECT_ROOT).as_posix()
        except ValueError:
            return str(resolved)

    manifest_label = display_path(manifest_path)
    preprocessor_label = display_path(preprocessor_path)
    return f"""# ML-02 — Temporal Split & Preprocessing

Trạng thái: hoàn thành tự động bằng `ml/scripts/prepare_ml02.py`.

## 1. Dữ liệu và nguyên tắc

- File: `{data_path.name}`
- SHA-256: `{dataset_hash}`
- Runtime: Python {platform.python_version()}, pandas {pd.__version__}, NumPy {np.__version__}
- Chunk size: {chunk_size:,} dòng
- Tỷ lệ mục tiêu theo số dòng: {target_ratio_text}; chỉ cắt tại ranh giới giữa hai `step`.
- Preprocessor chỉ fit trên train; validation/test/stress tuyệt đối không cập nhật mean, scale hoặc category.

## 2. Split manifest v1

{markdown_table(
    ["Split", "Step", "Số dòng", "% tập chính", "Fraud", "Fraud rate"],
    split_rows,
)}

Stress slice không dùng để chọn model, threshold hoặc báo headline metric vì chỉ chứa fraud do artifact cuối mô phỏng. Nó chỉ dùng cho kiểm thử khả năng phản ứng với tình huống cực đoan.

## 3. Phân bố loại giao dịch

Mỗi ô có dạng `tổng giao dịch / fraud`.

{markdown_table(headers, type_rows)}

## 4. Feature contract v1

- Raw field được phép: `step`, `type`, `amount`.
- Feature sinh ra: `log1p(amount)`, chu kỳ giờ và chu kỳ thứ trong tuần mô phỏng.
- Output sau chuẩn hóa/one-hot: {feature_names}.
- Số dòng dùng fit preprocessing: **{preprocessor.fitted_row_count:,}**.
- ID raw, nhãn, rule flag và các balance PaySim không đi vào model.
- Behavioral rolling feature chưa nằm trong stateless v1; khi thêm phải có state chỉ chứa giao dịch quá khứ và test offline/online parity.

## 5. Artifact tái lập

- Split manifest: `{manifest_label}`.
- Fitted preprocessing: `{preprocessor_label}`.
- Cả hai JSON nhỏ được commit; CSV và processed matrix vẫn chỉ nằm local.

## 6. Bước tiếp theo

ML-03 dùng đúng manifest và preprocessor này để huấn luyện Logistic Regression baseline; chọn model/threshold trên validation và chỉ mở test khi chốt pipeline.

## Chạy lại

```powershell
.\\.venv\\Scripts\\python.exe ml\\scripts\\prepare_ml02.py
```
"""


def run(args: argparse.Namespace) -> None:
    data_path = args.data.resolve()
    if not data_path.is_file():
        raise FileNotFoundError(f"Không tìm thấy PaySim tại: {data_path}")
    if args.chunk_size <= 0:
        raise ValueError("chunk-size phải lớn hơn 0")
    test_ratio = round(1.0 - args.train_ratio - args.validation_ratio, 12)
    ratios = (args.train_ratio, args.validation_ratio, test_ratio)
    if any(value <= 0 for value in ratios):
        raise ValueError("train/validation/test ratios phải dương")

    step_rows, step_fraud = collect_step_counts(
        data_path, chunk_size=args.chunk_size
    )
    max_step = max(step_rows)
    detected_normal_end = max(
        step for step, rows in step_rows.items() if rows > step_fraud[step]
    )
    normal_end_step = (
        detected_normal_end
        if args.normal_end_step is None
        else int(args.normal_end_step)
    )
    plan = derive_temporal_split_plan(
        step_rows,
        normal_end_step=normal_end_step,
        max_step=max_step,
        target_ratios=ratios,
    )
    preprocessor, raw_stats = fit_and_summarize(
        data_path,
        chunk_size=args.chunk_size,
        plan=plan,
    )
    validate_primary_split_stats(raw_stats)
    normal_rows = sum(
        int(raw_stats[name]["rows"])
        for name in ("train", "validation", "test")
    )
    stats = serializable_stats(raw_stats, normal_rows=normal_rows)
    dataset_hash = file_sha256(data_path)

    manifest: dict[str, object] = {
        "version": "paysim-temporal-split-v1",
        "dataset": {
            "file": data_path.name,
            "sha256": dataset_hash,
            "total_rows": sum(step_rows.values()),
            "normal_end_step": normal_end_step,
            "detected_last_step_with_legitimate": detected_normal_end,
            "max_step": max_step,
        },
        "policy": {
            "primary_use": ["train", "validation", "test"],
            "stress_use": "artifact_stress_test_only",
            "threshold_selection": "validation_only",
            "never_split_within_step": True,
        },
        "plan": plan.to_dict(),
        "splits": stats,
        "preprocessor_file": args.preprocessor.name,
    }
    write_json(args.manifest, manifest)
    preprocessor.save_json(args.preprocessor)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(
        build_report(
            data_path=data_path,
            dataset_hash=dataset_hash,
            plan=plan,
            stats=stats,
            preprocessor=preprocessor,
            chunk_size=args.chunk_size,
            manifest_path=args.manifest,
            preprocessor_path=args.preprocessor,
        ),
        encoding="utf-8",
    )

    print(f"ML-02 report: {args.report}")
    print(f"Split manifest: {args.manifest}")
    print(f"Preprocessor: {args.preprocessor}")
    for step_range in plan.ranges():
        values = stats[step_range.name]
        print(
            f"{step_range.name}: step {step_range.start}-{step_range.end}; "
            f"rows={values['rows']:,}; fraud={values['fraud']:,}"
        )


if __name__ == "__main__":
    run(parse_args())
