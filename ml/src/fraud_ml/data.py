"""Loading helpers for the public PaySim CSV dataset."""

from pathlib import Path
from typing import Final, Iterator, Sequence

import pandas as pd

from .schema import PAYSIM_COLUMNS, PaySimSchemaError, validate_paysim_schema


PAYSIM_READ_DTYPES: Final[dict[str, str]] = {
    # Read integer columns wide first. Narrow dtypes can silently wrap malformed
    # CSV values before validation (for example 257 -> 1 in int8).
    "step": "int64",
    "type": "category",
    "amount": "float64",
    "nameOrig": "string",
    "oldbalanceOrg": "float64",
    "newbalanceOrig": "float64",
    "nameDest": "string",
    "oldbalanceDest": "float64",
    "newbalanceDest": "float64",
    "isFraud": "int64",
    "isFlaggedFraud": "int64",
}


def _compact_validated_integers(frame: pd.DataFrame) -> pd.DataFrame:
    if frame["step"].between(-(2**15), 2**15 - 1).all():
        frame["step"] = frame["step"].astype("int16")
    frame["isFraud"] = frame["isFraud"].astype("int8")
    frame["isFlaggedFraud"] = frame["isFlaggedFraud"].astype("int8")
    return frame


def load_paysim_csv(
    path: str | Path,
    *,
    nrows: int | None = None,
    validate: bool = True,
) -> pd.DataFrame:
    """Load a PaySim CSV using stable, memory-conscious dtypes.

    Args:
        path: Local path to the PaySim CSV. The dataset must not be committed.
        nrows: Optional row limit for quick EDA and smoke tests.
        validate: Run strict schema and value checks after loading.

    Returns:
        A DataFrame whose columns follow the canonical PaySim order.

    Raises:
        FileNotFoundError: If ``path`` is not a local file.
        ValueError: If ``nrows`` is not positive.
        PaySimSchemaError: If the CSV cannot be parsed with the expected schema.
    """

    csv_path = Path(path).expanduser()
    if not csv_path.is_file():
        raise FileNotFoundError(f"PaySim CSV not found: {csv_path}")
    if nrows is not None and nrows <= 0:
        raise ValueError("nrows must be a positive integer or None")

    try:
        frame = pd.read_csv(
            csv_path,
            dtype=PAYSIM_READ_DTYPES,
            nrows=nrows,
            low_memory=False,
        )
    except (TypeError, ValueError) as exc:
        raise PaySimSchemaError(f"Could not parse PaySim CSV: {exc}") from exc

    if validate:
        validate_paysim_schema(frame)
        _compact_validated_integers(frame)

    # Avoid copying the full 6.36M-row frame when the source already uses the
    # canonical order. Reordering still protects train/serve column parity.
    if tuple(frame.columns) == PAYSIM_COLUMNS:
        return frame
    return frame.loc[:, list(PAYSIM_COLUMNS)]


def iter_paysim_csv(
    path: str | Path,
    *,
    columns: Sequence[str] | None = None,
    chunk_size: int = 250_000,
    validate_full_schema: bool = False,
) -> Iterator[pd.DataFrame]:
    """Yield stable PaySim chunks without loading the full CSV into memory.

    ``validate_full_schema`` is only available when all canonical columns are
    requested. Subset consumers must validate their own task-specific contract.
    """

    csv_path = Path(path).expanduser()
    if not csv_path.is_file():
        raise FileNotFoundError(f"PaySim CSV not found: {csv_path}")
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")

    selected = tuple(PAYSIM_COLUMNS if columns is None else columns)
    if not selected:
        raise ValueError("columns must not be empty")
    duplicate_columns = sorted(
        {column for column in selected if selected.count(column) > 1}
    )
    if duplicate_columns:
        raise ValueError(f"duplicate requested columns: {duplicate_columns}")
    unknown_columns = sorted(set(selected) - set(PAYSIM_COLUMNS))
    if unknown_columns:
        raise ValueError(f"unknown PaySim columns: {unknown_columns}")
    if validate_full_schema and set(selected) != set(PAYSIM_COLUMNS):
        raise ValueError("full schema validation requires all canonical columns")

    dtypes = {column: PAYSIM_READ_DTYPES[column] for column in selected}
    try:
        reader = pd.read_csv(
            csv_path,
            usecols=list(selected),
            dtype=dtypes,
            chunksize=chunk_size,
            low_memory=False,
        )
        for frame in reader:
            frame = frame.loc[:, list(selected)]
            if validate_full_schema:
                validate_paysim_schema(frame)
                _compact_validated_integers(frame)
            yield frame
    except (TypeError, ValueError, pd.errors.ParserError) as exc:
        raise PaySimSchemaError(f"Could not parse PaySim CSV chunks: {exc}") from exc
