"""Temporal split utilities that never split transactions from the same step."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

import numpy as np
import pandas as pd


TRAIN_SPLIT = "train"
VALIDATION_SPLIT = "validation"
TEST_SPLIT = "test"
STRESS_SPLIT = "stress"
EXCLUDED_SPLIT = "excluded"
PRIMARY_SPLITS = (TRAIN_SPLIT, VALIDATION_SPLIT, TEST_SPLIT)
ALL_SPLITS = (*PRIMARY_SPLITS, STRESS_SPLIT)


@dataclass(frozen=True)
class StepRange:
    """Inclusive range of PaySim steps assigned to one split."""

    name: str
    start: int
    end: int

    def __post_init__(self) -> None:
        if self.start <= 0:
            raise ValueError("step range start must be positive")
        if self.end < self.start:
            raise ValueError("step range end must be >= start")

    def to_dict(self) -> dict[str, int | str]:
        return {"name": self.name, "start": self.start, "end": self.end}


@dataclass(frozen=True)
class TemporalSplitPlan:
    """Complete-step chronological split plus an optional artifact/stress tail."""

    train: StepRange
    validation: StepRange
    test: StepRange
    stress: StepRange | None
    target_ratios: tuple[float, float, float]
    method: str = "closest_cumulative_rows_without_splitting_step"

    def __post_init__(self) -> None:
        ranges = [self.train, self.validation, self.test]
        if self.stress is not None:
            ranges.append(self.stress)
        if [item.name for item in ranges] != list(ALL_SPLITS[: len(ranges)]):
            raise ValueError("split ranges must use train/validation/test/stress order")
        for left, right in zip(ranges, ranges[1:]):
            if left.end + 1 != right.start:
                raise ValueError("split ranges must be contiguous and non-overlapping")
        if len(self.target_ratios) != 3 or not np.isclose(sum(self.target_ratios), 1.0):
            raise ValueError("target ratios must contain three values that sum to 1")
        if any(value <= 0 for value in self.target_ratios):
            raise ValueError("target ratios must be positive")

    @property
    def normal_end_step(self) -> int:
        return self.test.end

    @property
    def max_step(self) -> int:
        return self.stress.end if self.stress is not None else self.test.end

    def ranges(self) -> tuple[StepRange, ...]:
        values = (self.train, self.validation, self.test)
        return (*values, self.stress) if self.stress is not None else values

    def to_dict(self) -> dict[str, object]:
        return {
            "version": 1,
            "method": self.method,
            "target_ratios": {
                TRAIN_SPLIT: self.target_ratios[0],
                VALIDATION_SPLIT: self.target_ratios[1],
                TEST_SPLIT: self.target_ratios[2],
            },
            "ranges": {item.name: item.to_dict() for item in self.ranges()},
        }

    @classmethod
    def from_dict(cls, payload: Mapping[str, object]) -> "TemporalSplitPlan":
        ranges_payload = payload["ranges"]
        ratios_payload = payload["target_ratios"]
        if not isinstance(ranges_payload, Mapping) or not isinstance(ratios_payload, Mapping):
            raise TypeError("invalid temporal split manifest")

        def parse_range(name: str) -> StepRange:
            value = ranges_payload[name]
            if not isinstance(value, Mapping):
                raise TypeError(f"invalid {name} range")
            return StepRange(name, int(value["start"]), int(value["end"]))

        stress = parse_range(STRESS_SPLIT) if STRESS_SPLIT in ranges_payload else None
        return cls(
            train=parse_range(TRAIN_SPLIT),
            validation=parse_range(VALIDATION_SPLIT),
            test=parse_range(TEST_SPLIT),
            stress=stress,
            target_ratios=(
                float(ratios_payload[TRAIN_SPLIT]),
                float(ratios_payload[VALIDATION_SPLIT]),
                float(ratios_payload[TEST_SPLIT]),
            ),
            method=str(payload.get("method", "closest_cumulative_rows_without_splitting_step")),
        )


def _nearest_cutoff(
    cumulative_rows: pd.Series,
    *,
    target: float,
    eligible_steps: list[int],
) -> int:
    if not eligible_steps:
        raise ValueError("not enough observed steps to create all temporal splits")
    eligible = cumulative_rows.loc[eligible_steps]
    return int((eligible - target).abs().idxmin())


def derive_temporal_split_plan(
    step_counts: Mapping[int, int],
    *,
    normal_end_step: int,
    max_step: int | None = None,
    target_ratios: tuple[float, float, float] = (0.70, 0.15, 0.15),
) -> TemporalSplitPlan:
    """Choose complete-step cutoffs closest to cumulative row targets.

    The caller identifies ``normal_end_step`` during data-quality analysis. Rows
    after that point are assigned to a separate stress slice and never influence
    the primary 70/15/15 cutoffs.
    """

    if len(target_ratios) != 3 or not np.isclose(sum(target_ratios), 1.0):
        raise ValueError("target_ratios must contain three values that sum to 1")
    if any(value <= 0 for value in target_ratios):
        raise ValueError("target ratios must be positive")

    cleaned_counts = {int(step): int(count) for step, count in step_counts.items()}
    if any(step <= 0 or count <= 0 for step, count in cleaned_counts.items()):
        raise ValueError("step_counts must contain positive steps and row counts")
    if normal_end_step not in cleaned_counts:
        raise ValueError("normal_end_step must be present in step_counts")

    observed_normal_steps = sorted(
        step for step in cleaned_counts if step <= normal_end_step
    )
    if len(observed_normal_steps) < 3:
        raise ValueError("at least three observed normal steps are required")
    expected_normal_steps = list(
        range(observed_normal_steps[0], normal_end_step + 1)
    )
    if observed_normal_steps != expected_normal_steps:
        raise ValueError("normal step range must be continuous")

    rows_by_step = pd.Series(
        [cleaned_counts[step] for step in observed_normal_steps],
        index=observed_normal_steps,
        dtype="int64",
    )
    cumulative = rows_by_step.cumsum()
    normal_rows = int(cumulative.iloc[-1])
    train_end = _nearest_cutoff(
        cumulative,
        target=normal_rows * target_ratios[0],
        eligible_steps=observed_normal_steps[:-2],
    )
    validation_candidates = [
        step for step in observed_normal_steps if train_end < step < normal_end_step
    ]
    validation_end = _nearest_cutoff(
        cumulative,
        target=normal_rows * (target_ratios[0] + target_ratios[1]),
        eligible_steps=validation_candidates,
    )

    observed_max_step = max(cleaned_counts) if max_step is None else int(max_step)
    if observed_max_step < normal_end_step:
        raise ValueError("max_step cannot be smaller than normal_end_step")
    stress = (
        StepRange(STRESS_SPLIT, normal_end_step + 1, observed_max_step)
        if observed_max_step > normal_end_step
        else None
    )

    return TemporalSplitPlan(
        train=StepRange(TRAIN_SPLIT, observed_normal_steps[0], train_end),
        validation=StepRange(VALIDATION_SPLIT, train_end + 1, validation_end),
        test=StepRange(TEST_SPLIT, validation_end + 1, normal_end_step),
        stress=stress,
        target_ratios=target_ratios,
    )


def assign_temporal_split(
    steps: pd.Series,
    plan: TemporalSplitPlan,
    *,
    reject_outside: bool = True,
) -> pd.Series:
    """Assign each step to exactly one named split."""

    numeric_steps = pd.to_numeric(steps, errors="coerce")
    if numeric_steps.isna().any() or (numeric_steps % 1 != 0).any():
        raise ValueError("steps must contain finite integers")

    choices = [item.name for item in plan.ranges()]
    conditions = [numeric_steps.between(item.start, item.end) for item in plan.ranges()]
    assigned = pd.Series(
        np.select(conditions, choices, default=EXCLUDED_SPLIT),
        index=steps.index,
        dtype="string",
    )
    if reject_outside and assigned.eq(EXCLUDED_SPLIT).any():
        outside = sorted(numeric_steps[assigned.eq(EXCLUDED_SPLIT)].astype(int).unique())
        raise ValueError(f"steps outside temporal split plan: {outside}")
    return assigned
