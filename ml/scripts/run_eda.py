"""Run a reproducible, memory-conscious EDA for the PaySim dataset."""

from __future__ import annotations

import argparse
import hashlib
import math
import platform
import sys
import tempfile
from collections import Counter
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]
ML_SRC = PROJECT_ROOT / "ml" / "src"
if str(ML_SRC) not in sys.path:
    sys.path.insert(0, str(ML_SRC))

from fraud_ml.schema import PAYSIM_COLUMNS, PAYSIM_TRANSACTION_TYPES  # noqa: E402


DEFAULT_DATA_PATH = (
    PROJECT_ROOT / "data" / "raw" / "PS_20174392719_1491204439457_log.csv"
)
DEFAULT_REPORT_PATH = PROJECT_ROOT / "ml" / "reports" / "eda_summary.md"
DEFAULT_DICTIONARY_PATH = PROJECT_ROOT / "ml" / "reports" / "data_dictionary.md"
DEFAULT_FIGURES_DIR = PROJECT_ROOT / "ml" / "reports" / "figures"

EXPECTED_COLUMNS = list(PAYSIM_COLUMNS)
EXPECTED_TYPES = set(PAYSIM_TRANSACTION_TYPES)

DATA_DICTIONARY = [
    (
        "step",
        "int",
        "Giờ mô phỏng kể từ khi bắt đầu (1 step = 1 giờ).",
        "Có",
        "Có, chuyển thành đặc trưng thời gian.",
    ),
    ("type", "category", "Loại giao dịch.", "Có", "Có, one-hot encode."),
    ("amount", "float", "Số tiền giao dịch.", "Có", "Có, dùng log1p(amount)."),
    (
        "nameOrig",
        "string",
        "Mã tài khoản gửi.",
        "Có",
        "Không encode trực tiếp; chỉ tạo lịch sử trước giao dịch.",
    ),
    (
        "oldbalanceOrg",
        "float",
        "Số dư tài khoản gửi trước giao dịch.",
        "Có về thời điểm",
        "Loại khỏi model chính vì artifact cân bằng của PaySim.",
    ),
    (
        "newbalanceOrig",
        "float",
        "Số dư tài khoản gửi sau giao dịch.",
        "Không",
        "Loại: thông tin hậu giao dịch.",
    ),
    (
        "nameDest",
        "string",
        "Mã tài khoản nhận.",
        "Có",
        "Không encode trực tiếp; chỉ tạo lịch sử trước giao dịch.",
    ),
    (
        "oldbalanceDest",
        "float",
        "Số dư tài khoản nhận trước giao dịch.",
        "Có về thời điểm",
        "Loại khỏi model chính vì artifact cân bằng của PaySim.",
    ),
    (
        "newbalanceDest",
        "float",
        "Số dư tài khoản nhận sau giao dịch.",
        "Không",
        "Loại: thông tin hậu giao dịch.",
    ),
    ("isFraud", "binary", "Nhãn gian lận.", "Không", "Chỉ làm target, tuyệt đối không làm feature."),
    (
        "isFlaggedFraud",
        "binary",
        "Kết quả luật gắn cờ sẵn có của PaySim.",
        "Không",
        "Chỉ dùng EDA; loại khỏi model chính.",
    ),
]


class KMVEstimator:
    """Small-memory approximate distinct counter using k-minimum values."""

    def __init__(self, k: int = 8192) -> None:
        self.k = k
        self.values = np.array([], dtype=np.uint64)

    def add(self, hashes: np.ndarray) -> None:
        merged = np.unique(np.concatenate((self.values, hashes.astype(np.uint64))))
        if merged.size > self.k:
            merged = np.partition(merged, self.k - 1)[: self.k]
        self.values = merged

    def estimate(self) -> int:
        if self.values.size < self.k:
            return int(self.values.size)
        threshold = int(self.values.max())
        if threshold == 0:
            return int(self.values.size)
        return int(round((self.k - 1) * np.iinfo(np.uint64).max / threshold))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate the PaySim ML-01 EDA report.")
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA_PATH)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT_PATH)
    parser.add_argument("--dictionary", type=Path, default=DEFAULT_DICTIONARY_PATH)
    parser.add_argument("--figures-dir", type=Path, default=DEFAULT_FIGURES_DIR)
    parser.add_argument("--chunk-size", type=int, default=250_000)
    parser.add_argument("--legit-sample-size", type=int, default=200_000)
    return parser.parse_args()


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def add_counter(counter: Counter, values: pd.Series) -> None:
    counter.update({str(key): int(value) for key, value in values.items()})


def markdown_table(headers: list[str], rows: list[list[object]]) -> str:
    result = [
        "| " + " | ".join(headers) + " |",
        "|" + "|".join("---" for _ in headers) + "|",
    ]
    result.extend("| " + " | ".join(str(cell) for cell in row) + " |" for row in rows)
    return "\n".join(result)


def write_data_dictionary(path: Path) -> None:
    rows = [[name, dtype, meaning, available, model_use] for name, dtype, meaning, available, model_use in DATA_DICTIONARY]
    content = """# PaySim Data Dictionary

Quy ước `Có về thời điểm` nghĩa là trường tồn tại trước quyết định, nhưng vẫn bị loại khỏi model chính do artifact riêng của bộ PaySim.

"""
    content += markdown_table(
        ["Cột", "Kiểu", "Ý nghĩa", "Có tại lúc scoring?", "Quyết định dùng model"],
        rows,
    )
    content += """

## Feature được phép cho model v1

- `step` dưới dạng giờ trong ngày/ngày mô phỏng.
- `type`.
- `log1p(amount)`.
- Đặc trưng lịch sử sinh từ `nameOrig`/`nameDest`, nhưng chỉ dùng các giao dịch xảy ra trước giao dịch hiện tại.

## Feature bị cấm

- Target `isFraud` và luật có sẵn `isFlaggedFraud`.
- `newbalanceOrig`, `newbalanceDest` vì là thông tin hậu giao dịch.
- Các balance gốc trong model chính vì PaySim có artifact liên quan giao dịch fraud bị hủy.
- Mã tài khoản raw hoặc thống kê được tính bằng dữ liệu tương lai.
"""
    path.write_text(content, encoding="utf-8")


def count_sorted_duplicate_hashes(path: Path, total_rows: int) -> int:
    hashes = np.memmap(path, dtype=np.uint64, mode="r+", shape=(total_rows,))
    hashes.sort()
    duplicates = 0
    previous: int | None = None
    block_size = 1_000_000
    for start in range(0, total_rows, block_size):
        block = np.asarray(hashes[start : start + block_size])
        if block.size == 0:
            continue
        duplicates += int(np.count_nonzero(block[1:] == block[:-1]))
        if previous is not None and int(block[0]) == previous:
            duplicates += 1
        previous = int(block[-1])
    del hashes
    return duplicates


def save_figures(
    figures_dir: Path,
    total_rows: int,
    fraud_count: int,
    type_counts: Counter,
    type_fraud: Counter,
    step_counts: Counter,
    step_fraud: Counter,
    legit_amount_sample: np.ndarray,
    fraud_amounts: np.ndarray,
    flag_cross: Counter,
) -> None:
    figures_dir.mkdir(parents=True, exist_ok=True)
    plt.style.use("seaborn-v0_8-whitegrid")

    labels = ["Legitimate", "Fraud"]
    values = [total_rows - fraud_count, fraud_count]
    fig, ax = plt.subplots(figsize=(7, 4))
    bars = ax.bar(labels, values, color=["#2563EB", "#DC2626"])
    ax.set_yscale("symlog", linthresh=1)
    ax.set_ylabel("Số giao dịch (log scale)")
    ax.set_title("Mất cân bằng nhãn PaySim")
    ax.bar_label(bars, labels=[f"{value:,}" for value in values], padding=3)
    fig.tight_layout()
    fig.savefig(figures_dir / "01_class_distribution.png", dpi=160)
    plt.close(fig)

    transaction_types = sorted(type_counts)
    x = np.arange(len(transaction_types))
    totals = np.array([type_counts[item] for item in transaction_types])
    frauds = np.array([type_fraud[item] for item in transaction_types])
    fig, ax = plt.subplots(figsize=(9, 4.8))
    width = 0.38
    ax.bar(x - width / 2, totals, width, label="Tổng", color="#2563EB")
    ax.bar(x + width / 2, frauds, width, label="Fraud", color="#DC2626")
    ax.set_yscale("log")
    ax.set_xticks(x, transaction_types, rotation=20)
    ax.set_ylabel("Số giao dịch (log scale)")
    ax.set_title("Số lượng giao dịch và fraud theo loại")
    ax.legend()
    fig.tight_layout()
    fig.savefig(figures_dir / "02_transactions_by_type.png", dpi=160)
    plt.close(fig)

    fraud_rates = np.divide(frauds, totals, out=np.zeros_like(frauds, dtype=float), where=totals > 0) * 100
    fig, ax = plt.subplots(figsize=(9, 4.8))
    bars = ax.bar(transaction_types, fraud_rates, color="#F97316")
    ax.set_ylabel("Fraud rate (%)")
    ax.set_title("Tỷ lệ fraud theo loại giao dịch")
    ax.bar_label(bars, labels=[f"{value:.3f}%" for value in fraud_rates], padding=3)
    ax.tick_params(axis="x", rotation=20)
    fig.tight_layout()
    fig.savefig(figures_dir / "03_fraud_rate_by_type.png", dpi=160)
    plt.close(fig)

    steps = sorted(int(value) for value in step_counts)
    days = sorted({(step - 1) // 24 + 1 for step in steps})
    daily_total = Counter()
    daily_fraud = Counter()
    for step in steps:
        day = (step - 1) // 24 + 1
        daily_total[day] += step_counts[str(step)]
        daily_fraud[day] += step_fraud[str(step)]
    daily_rate = [100 * daily_fraud[day] / daily_total[day] for day in days]
    fig, (ax_volume, ax_rate) = plt.subplots(
        2, 1, figsize=(10, 7), sharex=True, gridspec_kw={"height_ratios": [1, 1.4]}
    )
    ax_volume.bar(days, [daily_total[day] for day in days], color="#2563EB")
    ax_volume.set_yscale("log")
    ax_volume.set_ylabel("Tổng GD (log)")
    ax_volume.set_title("Khối lượng và tỷ lệ fraud theo thời gian")
    ax_rate.plot(days, daily_rate, color="#DC2626", linewidth=1.8)
    ax_rate.set_xlabel("Ngày mô phỏng")
    ax_rate.set_ylabel("Fraud rate (%)")
    ax_rate.set_ylim(bottom=0)
    fig.tight_layout()
    fig.savefig(figures_dir / "04_fraud_rate_over_time.png", dpi=160)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 4.8))
    available_amounts = [
        values for values in (legit_amount_sample, fraud_amounts) if values.size
    ]
    if available_amounts:
        max_log_amount = max(float(np.log1p(values).max()) for values in available_amounts)
        bins = np.linspace(0, max_log_amount, 60)
        if legit_amount_sample.size:
            ax.hist(np.log1p(legit_amount_sample), bins=bins, density=True, alpha=0.65, label="Legitimate sample", color="#2563EB")
        if fraud_amounts.size:
            ax.hist(np.log1p(fraud_amounts), bins=bins, density=True, alpha=0.65, label="Fraud", color="#DC2626")
        ax.legend()
    else:
        ax.text(0.5, 0.5, "Không có amount hợp lệ", ha="center", va="center", transform=ax.transAxes)
    ax.set_xlabel("log1p(amount)")
    ax.set_ylabel("Mật độ")
    ax.set_title("Phân bố số tiền theo nhãn")
    fig.tight_layout()
    fig.savefig(figures_dir / "05_amount_distribution.png", dpi=160)
    plt.close(fig)

    cross_labels = ["Legit / not flagged", "Legit / flagged", "Fraud / not flagged", "Fraud / flagged"]
    cross_values = [flag_cross[(0, 0)], flag_cross[(0, 1)], flag_cross[(1, 0)], flag_cross[(1, 1)]]
    fig, ax = plt.subplots(figsize=(9, 4.8))
    bars = ax.bar(cross_labels, cross_values, color=["#2563EB", "#60A5FA", "#F97316", "#DC2626"])
    ax.set_yscale("symlog")
    ax.set_ylabel("Số giao dịch (symlog)")
    ax.set_title("Nhãn fraud so với luật isFlaggedFraud")
    ax.bar_label(bars, labels=[f"{value:,}" for value in cross_values], padding=3)
    ax.tick_params(axis="x", rotation=18)
    fig.tight_layout()
    fig.savefig(figures_dir / "06_flagged_vs_label.png", dpi=160)
    plt.close(fig)


def run_eda(args: argparse.Namespace) -> None:
    data_path = args.data.resolve()
    if not data_path.exists():
        raise FileNotFoundError(f"Không tìm thấy PaySim tại: {data_path}")
    if args.chunk_size <= 0:
        raise ValueError("chunk-size phải lớn hơn 0")
    if args.legit_sample_size <= 0:
        raise ValueError("legit-sample-size phải lớn hơn 0")

    header = pd.read_csv(data_path, nrows=0).columns.tolist()
    if header != EXPECTED_COLUMNS:
        raise ValueError(f"Schema không đúng. Mong đợi {EXPECTED_COLUMNS}, nhận được {header}")

    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.dictionary.parent.mkdir(parents=True, exist_ok=True)
    args.figures_dir.mkdir(parents=True, exist_ok=True)
    processed_dir = PROJECT_ROOT / "data" / "processed"
    processed_dir.mkdir(parents=True, exist_ok=True)

    total_rows = 0
    fraud_count = 0
    flagged_count = 0
    missing = Counter()
    invalid = Counter()
    type_counts = Counter()
    type_fraud = Counter()
    step_counts = Counter()
    step_fraud = Counter()
    flag_cross = Counter()
    amount_stats = {
        0: {"count": 0, "sum": 0.0, "min": math.inf, "max": -math.inf},
        1: {"count": 0, "sum": 0.0, "min": math.inf, "max": -math.inf},
    }
    origin_distinct = KMVEstimator()
    destination_distinct = KMVEstimator()
    legit_sample_hashes = np.array([], dtype=np.uint64)
    legit_sample_amounts = np.array([], dtype=float)
    fraud_samples: list[np.ndarray] = []

    hash_temp = tempfile.NamedTemporaryFile(
        prefix="paysim-row-hashes-", suffix=".bin", dir=processed_dir, delete=False
    )
    hash_path = Path(hash_temp.name)

    try:
        for chunk in pd.read_csv(data_path, chunksize=args.chunk_size, low_memory=False):
            total_rows += len(chunk)
            missing.update({column: int(value) for column, value in chunk.isna().sum().items()})

            numeric_columns = [
                "step",
                "amount",
                "oldbalanceOrg",
                "newbalanceOrig",
                "oldbalanceDest",
                "newbalanceDest",
                "isFraud",
                "isFlaggedFraud",
            ]
            numeric_values: dict[str, pd.Series] = {}
            for column in numeric_columns:
                converted = pd.to_numeric(chunk[column], errors="coerce")
                numeric_values[column] = converted
                raw_missing = chunk[column].isna()
                invalid["numeric_unparseable"] += int(
                    (converted.isna() & ~raw_missing).sum()
                )
                finite_values = converted.dropna().to_numpy(dtype=float)
                invalid["numeric_nonfinite"] += int(
                    np.count_nonzero(~np.isfinite(finite_values))
                )

            fraud = numeric_values["isFraud"]
            flagged = numeric_values["isFlaggedFraud"]
            amount = numeric_values["amount"]
            step_numeric = numeric_values["step"]
            fraud_count += int((fraud == 1).sum())
            flagged_count += int((flagged == 1).sum())
            invalid["label_not_binary"] += int((~fraud.isin([0, 1])).sum())
            invalid["flag_not_binary"] += int((~flagged.isin([0, 1])).sum())
            invalid["amount_negative"] += int((amount < 0).sum())
            invalid["step_non_positive"] += int((step_numeric <= 0).sum())
            for balance_column in ["oldbalanceOrg", "newbalanceOrig", "oldbalanceDest", "newbalanceDest"]:
                invalid[f"{balance_column}_negative"] += int(
                    (numeric_values[balance_column] < 0).sum()
                )
            invalid["unknown_type"] += int((~chunk["type"].isin(EXPECTED_TYPES)).sum())

            add_counter(type_counts, chunk["type"].value_counts())
            add_counter(type_fraud, chunk.loc[fraud == 1, "type"].value_counts())
            add_counter(step_counts, chunk["step"].value_counts())
            add_counter(step_fraud, chunk.loc[fraud == 1, "step"].value_counts())
            for pair, count in pd.crosstab(fraud, flagged).stack().items():
                flag_cross[(int(pair[0]), int(pair[1]))] += int(count)

            for label in (0, 1):
                values = amount[(fraud == label) & np.isfinite(amount)].dropna()
                if values.empty:
                    continue
                stats = amount_stats[label]
                stats["count"] += int(values.size)
                stats["sum"] += float(values.sum())
                stats["min"] = min(stats["min"], float(values.min()))
                stats["max"] = max(stats["max"], float(values.max()))

            row_hashes = pd.util.hash_pandas_object(
                chunk, index=False, categorize=False
            ).to_numpy(dtype=np.uint64)

            fraud_values = amount[(fraud == 1) & np.isfinite(amount)].dropna().to_numpy(dtype=float)
            if fraud_values.size:
                fraud_samples.append(fraud_values)

            legit_mask = ((fraud == 0) & amount.notna() & np.isfinite(amount)).to_numpy()
            candidate_hashes = row_hashes[legit_mask]
            candidate_amounts = amount.to_numpy(dtype=float)[legit_mask]
            if candidate_hashes.size:
                combined_hashes = np.concatenate((legit_sample_hashes, candidate_hashes))
                combined_amounts = np.concatenate((legit_sample_amounts, candidate_amounts))
                if combined_hashes.size > args.legit_sample_size:
                    keep = np.argpartition(
                        combined_hashes, args.legit_sample_size - 1
                    )[: args.legit_sample_size]
                    combined_hashes = combined_hashes[keep]
                    combined_amounts = combined_amounts[keep]
                legit_sample_hashes = combined_hashes
                legit_sample_amounts = combined_amounts

            origin_distinct.add(
                pd.util.hash_pandas_object(chunk["nameOrig"], index=False).to_numpy(dtype=np.uint64)
            )
            destination_distinct.add(
                pd.util.hash_pandas_object(chunk["nameDest"], index=False).to_numpy(dtype=np.uint64)
            )
            row_hashes.tofile(hash_temp)

        hash_temp.close()
        duplicate_rows = count_sorted_duplicate_hashes(hash_path, total_rows)
    finally:
        if not hash_temp.closed:
            hash_temp.close()
        hash_path.unlink(missing_ok=True)

    legit_amount_sample = legit_sample_amounts
    fraud_amounts = (
        np.concatenate(fraud_samples) if fraud_samples else np.array([], dtype=float)
    )

    save_figures(
        args.figures_dir,
        total_rows,
        fraud_count,
        type_counts,
        type_fraud,
        step_counts,
        step_fraud,
        legit_amount_sample,
        fraud_amounts,
        flag_cross,
    )
    write_data_dictionary(args.dictionary)

    type_rows = []
    for transaction_type in sorted(type_counts):
        count = type_counts[transaction_type]
        frauds = type_fraud[transaction_type]
        type_rows.append(
            [transaction_type, f"{count:,}", f"{frauds:,}", f"{100 * frauds / count:.4f}%"]
        )

    amount_rows = []
    for label, name, sample in [
        (0, "Legitimate", legit_amount_sample),
        (1, "Fraud", fraud_amounts),
    ]:
        stats = amount_stats[label]
        if stats["count"] and sample.size:
            mean_value = f"{stats['sum'] / stats['count']:,.2f}"
            median_value = f"{np.median(sample):,.2f}"
            p95_value = f"{np.quantile(sample, 0.95):,.2f}"
            max_value = f"{stats['max']:,.2f}"
        else:
            mean_value = median_value = p95_value = max_value = "N/A"
        amount_rows.append(
            [
                name,
                f"{stats['count']:,}",
                mean_value,
                median_value,
                p95_value,
                max_value,
            ]
        )

    negative_balance_count = sum(
        invalid[f"{column}_negative"]
        for column in ["oldbalanceOrg", "newbalanceOrig", "oldbalanceDest", "newbalanceDest"]
    )
    quality_rows = [
        ["Ô bị thiếu", f"{sum(missing.values()):,}", "Tổng trên toàn bộ 11 cột"],
        ["Dòng trùng", f"{duplicate_rows:,}", "Đếm theo hash 64-bit của toàn dòng"],
        ["Numeric không parse được", f"{invalid['numeric_unparseable']:,}", "Ngoài ô vốn đã thiếu"],
        ["Numeric NaN/Infinity", f"{invalid['numeric_nonfinite']:,}", "Không tính ô thiếu"],
        ["Amount âm", f"{invalid['amount_negative']:,}", "Không hợp lệ nếu > 0"],
        ["Balance âm", f"{negative_balance_count:,}", "Tổng trên bốn cột balance"],
        ["Step không dương", f"{invalid['step_non_positive']:,}", "Không hợp lệ nếu > 0"],
        ["Nhãn ngoài 0/1", f"{invalid['label_not_binary']:,}", "isFraud"],
        ["Flag ngoài 0/1", f"{invalid['flag_not_binary']:,}", "isFlaggedFraud"],
        ["Loại giao dịch lạ", f"{invalid['unknown_type']:,}", "Ngoài 5 loại PaySim"],
    ]

    min_step = min(int(value) for value in step_counts)
    max_step = max(int(value) for value in step_counts)
    legitimate_steps = [
        step
        for step in range(min_step, max_step + 1)
        if step_counts[str(step)] > step_fraud[str(step)]
    ]
    last_day_start = ((max_step - 1) // 24) * 24 + 1
    last_day_rows = sum(step_counts[str(step)] for step in range(last_day_start, max_step + 1))
    last_day_frauds = sum(step_fraud[str(step)] for step in range(last_day_start, max_step + 1))
    last_day_rate = 100 * last_day_frauds / last_day_rows if last_day_rows else 0.0

    if not legitimate_steps:
        tail_note = (
            "Dataset không có giao dịch legitimate; không thể dùng trực tiếp để "
            "đánh giá supervised temporal holdout."
        )
    else:
        last_legit_step = max(legitimate_steps)
        tail_start = last_legit_step + 1
        if tail_start <= max_step:
            tail_rows = sum(
                step_counts[str(step)] for step in range(tail_start, max_step + 1)
            )
            tail_frauds = sum(
                step_fraud[str(step)] for step in range(tail_start, max_step + 1)
            )
            tail_note = (
                f"Luồng giao dịch legitimate kết thúc ở step {last_legit_step}; "
                f"phần đuôi step {tail_start}–{max_step} có "
                f"{tail_frauds:,}/{tail_rows:,} fraud. Riêng ngày cuối không đầy đủ "
                f"(step {last_day_start}–{max_step}) có "
                f"{last_day_frauds:,}/{last_day_rows:,} fraud ({last_day_rate:.1f}%). "
                "Đây là artifact biên do mẫu số co lại, không phải xu hướng vận hành "
                "bình thường. ML-02 phải xử lý và ghi rõ phần đuôi này trước khi "
                "chốt temporal split."
            )
        else:
            tail_note = (
                "Không có phần đuôi all-fraud sau giao dịch legitimate cuối cùng. "
                f"Ngày cuối có {last_day_frauds:,}/{last_day_rows:,} fraud "
                f"({last_day_rate:.1f}%)."
            )

    report = f"""# PaySim EDA Summary

Trạng thái: hoàn thành tự động bằng `ml/scripts/run_eda.py`.

## 1. Dataset

- Nguồn: [Synthetic Financial Datasets For Fraud Detection — Kaggle](https://www.kaggle.com/datasets/ealaxi/paysim1/data)
- File: `{data_path.name}`
- SHA-256: `{file_sha256(data_path)}`
- Kích thước CSV: {data_path.stat().st_size:,} bytes
- Số dòng/cột: **{total_rows:,} / {len(EXPECTED_COLUMNS)}**
- Khoảng thời gian mô phỏng: step **{min_step}–{max_step}**
- Số tài khoản gửi khác nhau (KMV estimate): **{origin_distinct.estimate():,}**
- Số tài khoản nhận khác nhau (KMV estimate): **{destination_distinct.estimate():,}**
- Runtime: Python {platform.python_version()}, pandas {pd.__version__}, NumPy {np.__version__}, Matplotlib {matplotlib.__version__}
- Tham số EDA: chunk size {args.chunk_size:,}; legitimate hash sample tối đa {args.legit_sample_size:,} dòng

PaySim là dữ liệu tổng hợp. Kết quả trên bộ này không được diễn giải là chất lượng của một hệ thống ngân hàng production.

## 2. Chất lượng dữ liệu

{markdown_table(["Kiểm tra", "Số lượng", "Ghi chú"], quality_rows)}

## 3. Mất cân bằng nhãn

- Fraud: **{fraud_count:,}/{total_rows:,} ({100 * fraud_count / total_rows:.4f}%)**.
- Legitimate: **{total_rows - fraud_count:,}/{total_rows:,} ({100 * (total_rows - fraud_count) / total_rows:.4f}%)**.
- `isFlaggedFraud = 1`: **{flagged_count:,}** giao dịch.
- Accuracy không phù hợp làm KPI chính; các bước model sẽ dùng PR-AUC và Precision/Recall tại threshold vận hành.

![Phân bố nhãn](figures/01_class_distribution.png)

## 4. Fraud theo loại giao dịch

{markdown_table(["Type", "Tổng", "Fraud", "Fraud rate"], type_rows)}

![Số lượng theo loại](figures/02_transactions_by_type.png)

![Fraud rate theo loại](figures/03_fraud_rate_by_type.png)

## 5. Fraud theo thời gian

![Fraud rate theo ngày mô phỏng](figures/04_fraud_rate_over_time.png)

{tail_note}

Temporal split ở ML-02 phải giữ nguyên thứ tự `step` và kiểm tra mỗi tập vẫn có đủ fraud; không random split toàn bộ.

## 6. Phân bố số tiền

Median và p95 của legitimate được ước lượng bằng mẫu hash xác định gồm {legit_amount_sample.size:,} dòng, ổn định khi đổi chunk size; fraud dùng toàn bộ bản ghi fraud. Count/mean/max là số liệu toàn bộ dữ liệu.

{markdown_table(["Nhãn", "Số dòng", "Mean", "Median (sample)", "P95 (sample)", "Max"], amount_rows)}

![Phân bố amount](figures/05_amount_distribution.png)

## 7. Luật gắn cờ có sẵn

{markdown_table(
    ["isFraud", "isFlaggedFraud", "Số giao dịch"],
    [
        [0, 0, f"{flag_cross[(0, 0)]:,}"],
        [0, 1, f"{flag_cross[(0, 1)]:,}"],
        [1, 0, f"{flag_cross[(1, 0)]:,}"],
        [1, 1, f"{flag_cross[(1, 1)]:,}"],
    ],
)}

![isFlaggedFraud so với nhãn](figures/06_flagged_vs_label.png)

`isFlaggedFraud` là đầu ra của một luật có sẵn, nên chỉ dùng để phân tích và bị loại khỏi model chính.

## 8. Feature leakage và khả năng dùng realtime

- Chỉ dùng `isFraud` làm target.
- Loại `isFlaggedFraud`, `newbalanceOrig` và `newbalanceDest` khỏi feature.
- Model chính cũng loại các balance gốc để tránh artifact riêng của PaySim.
- Không encode trực tiếp `nameOrig`/`nameDest`; chỉ dùng chúng để tạo rolling feature từ các giao dịch trước thời điểm hiện tại.
- Feature chi tiết được ghi tại [data_dictionary.md](data_dictionary.md).

## 9. Kết luận ML-01

- Dữ liệu lệch lớp rất mạnh, nên PR-AUC và Precision–Recall là trọng tâm.
- Cần temporal split và pipeline feature tuần tự để tránh nhìn thấy dữ liệu tương lai.
- PaySim là synthetic và pattern fraud có tính mô phỏng; điểm model cao không đồng nghĩa bank-grade.
- Bước tiếp theo là ML-02: temporal split, preprocessing và kiểm thử offline/online feature parity.

## Chạy lại

```powershell
.\\.venv\\Scripts\\python.exe ml\\scripts\\run_eda.py
```
"""
    args.report.write_text(report, encoding="utf-8")
    print(f"EDA hoàn thành: {args.report}")
    print(f"Data dictionary: {args.dictionary}")
    print(f"Rows={total_rows:,}; fraud={fraud_count:,}; duplicates={duplicate_rows:,}")


if __name__ == "__main__":
    run_eda(parse_args())
