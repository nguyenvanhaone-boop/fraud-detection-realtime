"""Bounded PaySim CSV replay using the public transaction API contract.

The replay deliberately forwards only fields available to the online scorer:
step, type, and amount. PaySim labels, balances, and rule flags never leave
the local CSV reader.
"""

from __future__ import annotations

import argparse
import csv
import getpass
import json
import math
import re
import sys
import uuid
from pathlib import Path
from typing import Iterator
from decimal import Decimal, InvalidOperation

from http.client import HTTPException
from urllib.error import URLError

from .run import ApiClient, SimulatorError, api_url, credentials, send_stream

REQUIRED_COLUMNS = {"step", "type", "amount"}
MAX_COUNT = 1000


def paysim_transactions(
    path: str | Path,
    *,
    run_id: str,
    count: int,
    start_row: int = 1,
) -> Iterator[dict[str, object]]:
    """Yield a bounded, deterministic API payload stream from PaySim CSV."""

    if not 1 <= count <= MAX_COUNT:
        raise ValueError(f"count must be between 1 and {MAX_COUNT}")
    if not 1 <= start_row <= 999999999 - count + 1:
        raise ValueError("selected row numbers must fit 1-999999999")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", run_id):
        raise ValueError("run-id must contain 1-40 letters, digits, underscores or hyphens")
    source = Path(path)
    with source.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        columns = set(reader.fieldnames or ())
        if len(columns) != len(reader.fieldnames or ()):
            raise ValueError("PaySim CSV contains duplicate column names")
        missing = sorted(REQUIRED_COLUMNS - columns)
        if missing:
            raise ValueError(f"PaySim CSV is missing columns: {missing}")
        emitted = 0
        previous_step: int | None = None
        for row_number, row in enumerate(reader, start=1):
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"PaySim row {row_number} has an inconsistent column count")
            raw_step, raw_type, raw_amount = (
                row.get("step"), row.get("type"), row.get("amount")
            )
            if raw_step is None or raw_type is None or raw_amount is None:
                raise ValueError(f"PaySim row {row_number} has a missing API field")
            try:
                step = int(raw_step)
                decimal_amount = Decimal(str(raw_amount))
            except (TypeError, ValueError, InvalidOperation) as exc:
                raise ValueError(f"PaySim row {row_number} has invalid step/amount") from exc
            if not 1 <= step <= 2147483647 or not decimal_amount.is_finite() or not 0 <= decimal_amount <= Decimal("99999999999999.99"):
                raise ValueError(f"PaySim row {row_number} has out-of-range step/amount")
            if previous_step is not None and step < previous_step:
                raise ValueError("PaySim rows must be ordered by non-decreasing step")
            if decimal_amount != decimal_amount.quantize(Decimal("0.01")):
                raise ValueError(f"PaySim row {row_number} has more than two decimal places")
            if raw_type not in {"PAYMENT", "CASH_IN", "CASH_OUT", "TRANSFER", "DEBIT"}:
                raise ValueError(f"PaySim row {row_number} has unknown type")
            previous_step = step
            if row_number < start_row:
                continue
            emitted += 1
            yield {
                "transaction_id": f"paysim-{run_id}-{row_number:09d}",
                "step": step,
                "type": raw_type,
                "amount": f"{decimal_amount:.2f}",
            }
            if emitted >= count:
                return
        raise ValueError(f"PaySim CSV ended before requested count: found {emitted} of {count} rows")


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(
        description="Replay a bounded PaySim CSV prefix; labels are never sent to the API."
    )
    result.add_argument("csv_path", type=Path)
    result.add_argument("--api-url", type=api_url, default="http://127.0.0.1:8000")
    result.add_argument("--count", type=int, default=100)
    result.add_argument("--start-row", type=int, default=1)
    result.add_argument("--run-id", default=None)
    result.add_argument("--interval", type=float, default=0.1)
    result.add_argument("--dry-run", action="store_true")
    group = result.add_mutually_exclusive_group()
    group.add_argument("--username")
    group.add_argument("--credentials-file", type=Path)
    result.add_argument("--timeout", type=float, default=10)
    result.add_argument("--retries", type=int, default=3)
    return result


def main(argv: list[str] | None = None) -> int:
    cli = parser()
    args = cli.parse_args(argv)
    run_id = args.run_id or uuid.uuid4().hex[:16]
    if not math.isfinite(args.interval) or not 0.1 <= args.interval <= 60:
        cli.error("interval must be 0.1-60 seconds")
    if not math.isfinite(args.timeout) or not 1 <= args.timeout <= 60 or not 0 <= args.retries <= 5:
        cli.error("timeout must be 1-60 seconds and retries 0-5")
    report = {"event": "summary", "generator": "paysim-csv-v1", "requested": args.count,
              "start_row": args.start_row, "created": 0, "replayed": 0,
              "status": "started", "run_id": run_id}
    client = None
    attempted_login = False
    exit_code = 0
    try:
        # Validate the complete bounded batch before producing output or logging in.
        rows = list(paysim_transactions(
            args.csv_path,
            run_id=run_id,
            count=args.count,
            start_row=args.start_row,
        ))
        if args.dry_run:
            for payload in rows:
                print(json.dumps(payload), flush=True)
            return 0
        if args.credentials_file:
            username, password = credentials(args.credentials_file)
        else:
            username = args.username or input("Analyst username: ")
            password = getpass.getpass("Password: ")
        client = ApiClient(args.api_url, args.timeout, args.retries)
        attempted_login = True
        client.login(username, password)
        send_stream(client, iter(rows), args.interval, report, lambda value: print(json.dumps(value), flush=True))
        report["status"] = "complete"
    except KeyboardInterrupt:
        report["status"] = "interrupted"
        exit_code = 130
    except (OSError, UnicodeError, ValueError, SimulatorError, csv.Error, EOFError, InvalidOperation) as exc:
        report["status"] = "failed"
        print(str(exc) if isinstance(exc, (ValueError, SimulatorError)) else "Local input/CSV error; check file access and format", file=sys.stderr)
        exit_code = 1
    finally:
        if attempted_login and client is not None:
            try:
                client.logout()
            except (SimulatorError, OSError, URLError, HTTPException):
                print("Logout unconfirmed; the server session expires within 8 hours.", file=sys.stderr)
        if not args.dry_run:
            print(json.dumps(report), flush=True)
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
