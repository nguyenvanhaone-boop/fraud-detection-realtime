"""Bounded, reproducible synthetic traffic. Uses only the Python standard library."""

import argparse
import getpass
import hashlib
import json
import math
import re
import sys
import time
import uuid
from collections.abc import Callable, Iterator
from http.client import HTTPException
from http.cookiejar import CookieJar
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, HTTPCookieProcessor, Request, build_opener

TYPES = ("PAYMENT", "CASH_IN", "CASH_OUT", "TRANSFER", "DEBIT")
RETRYABLE = {500, 502, 503, 504}
VERSION = "synthetic-v1"


class SimulatorError(Exception):
    """An actionable error safe to print without server bodies or credentials."""


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # Never forward credentials or transaction writes to a redirect target.
        return None


def transactions(run_id: str, seed: int, count: int, start_step: int,
                 scenario: str) -> Iterator[dict]:
    for index in range(count):
        # Per-row hashes keep prefixes identical when count increases or a run resumes.
        digest = hashlib.sha256(f"{VERSION}:{seed}:{index}".encode()).digest()
        kind = TYPES[digest[0] % len(TYPES)]
        cents = 100 + int.from_bytes(digest[1:5], "big") % 5000000
        if scenario == "mixed" and (index + 1) % 10 == 0:
            kind = "TRANSFER"
            cents = 100000000 + int.from_bytes(digest[5:9], "big") % 400000000
        yield {
            "transaction_id": f"sim-{run_id}-{index + 1:06d}",
            "step": start_step + index // 10,
            "type": kind,
            "amount": f"{cents // 100}.{cents % 100:02d}",
        }


class ApiClient:
    def __init__(self, base_url: str, timeout: float = 10,
                 retries: int = 3, sleep: Callable[[float], None] = time.sleep):
        self.base_url = base_url
        self.timeout = timeout
        self.retries = retries
        self.sleep = sleep
        self.opener = build_opener(NoRedirect(), HTTPCookieProcessor(CookieJar()))

    def request(self, path: str, payload: dict) -> tuple[int, dict]:
        request = Request(self.base_url + path, data=json.dumps(payload).encode(),
                          headers={"Content-Type": "application/json", "X-Requested-With": "FraudShield"})
        try:
            with self.opener.open(request, timeout=self.timeout) as response:
                status = response.status
                try:
                    body = json.load(response)
                except (ValueError, UnicodeError):
                    raise SimulatorError("API returned invalid JSON; rerun with the same run ID") from None
                if not isinstance(body, dict):
                    raise SimulatorError("API returned an unexpected response")
                return status, body
        except HTTPError as exc:
            status = exc.code
            exc.close()
            return status, {}

    def login(self, username: str, password: str) -> None:
        try:
            status, user = self.request("/api/auth/login", {"username": username, "password": password})
        except (OSError, URLError, HTTPException):
            raise SimulatorError("Cannot connect to login endpoint; check API URL and service") from None
        if status == 429:
            raise SimulatorError("Login rate limit reached; wait 15 minutes")
        if status != 200:
            raise SimulatorError(f"Login failed (HTTP {status}); check account and API configuration")
        if user.get("role") != "analyst":
            raise SimulatorError("An analyst account is required; viewer cannot send transactions")

    def logout(self) -> None:
        status, _ = self.request("/api/auth/logout", {})
        if status not in (200, 401):
            raise SimulatorError("Logout could not be confirmed")

    def send(self, payload: dict) -> tuple[int, dict]:
        for attempt in range(self.retries + 1):
            try:
                status, result = self.request("/api/transactions", payload)
            except (OSError, URLError, HTTPException):
                status, result = 0, {}
            if status in (200, 201):
                if result.get("transaction") != payload or result.get("decision", "missing") not in (
                    None, "APPROVE", "REVIEW", "BLOCK_SIMULATED"
                ):
                    raise SimulatorError("API response does not match the transaction contract")
                if result["decision"] is not None:
                    policy = result.get("decision_policy")
                    if not isinstance(policy, dict) or policy.get("mode") != "demo" or policy.get("simulated") is not True:
                        raise SimulatorError("API decision must carry an explicit simulated policy")
                score = result.get("model_score")
                if isinstance(score, bool) or not isinstance(score, (int, float)) or not 0 <= score <= 1:
                    raise SimulatorError("API returned an invalid model score")
                return status, result
            if status != 0 and status not in RETRYABLE:
                reasons = {401: "Session expired; sign in on a new run", 403: "Analyst permission denied",
                           409: "ID already has different data; restore original run settings or use a new run ID",
                           422: "Transaction rejected by API validation", 429: "Rate limit reached; stop and retry later"}
                raise SimulatorError(reasons.get(status, f"Unexpected HTTP {status}; check API configuration"))
            if attempt < self.retries:
                self.sleep(min(2 ** attempt, 4))
        raise SimulatorError("Connection/server retries exhausted; result may be saved, rerun with the same run ID")


def send_stream(client: ApiClient, rows: Iterator[dict], interval: float,
                report: dict, emit: Callable[[dict], None],
                sleep: Callable[[float], None] = time.sleep) -> None:
    for index, payload in enumerate(rows):
        if index:
            sleep(interval)
        report["current_transaction_id"] = payload["transaction_id"]
        status, result = client.send(payload)
        key = "created" if status == 201 else "replayed"
        report[key] += 1
        emit({"event": key, "transaction_id": payload["transaction_id"],
              "model_score": result["model_score"], "decision": result["decision"]})


def api_url(value: str) -> str:
    parsed = urlsplit(value)
    try:
        port = parsed.port
    except ValueError:
        raise argparse.ArgumentTypeError("Invalid API port") from None
    if (not parsed.hostname or parsed.username is not None or parsed.password is not None
            or parsed.query or parsed.fragment or parsed.path not in ("", "/") or port == 0):
        raise argparse.ArgumentTypeError("API URL must be an origin without credentials, path, query or fragment")
    if parsed.scheme != "https" and not (parsed.scheme == "http" and parsed.hostname in ("localhost", "127.0.0.1", "::1")):
        raise argparse.ArgumentTypeError("Use HTTPS, or HTTP on localhost/127.0.0.1/::1 through an SSH tunnel")
    return value.rstrip("/")


def credentials(path: Path) -> tuple[str, str]:
    if path.stat().st_mode & 0o077:
        raise SimulatorError("Credential file must be private: chmod 600 FILE")
    values = {}
    for line in path.read_text().splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        key, sep, value = line.partition("=")
        if not sep or key in values:
            raise SimulatorError("Invalid credential file; use KEY=value lines without duplicates")
        values[key] = value
    username, password = values.get("ANALYST_USERNAME", ""), values.get("ANALYST_PASSWORD", "")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", username) or not 1 <= len(password) <= 256:
        raise SimulatorError("Credential file needs ANALYST_USERNAME and ANALYST_PASSWORD")
    return username, password


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(description="Send synthetic demo transactions; scores are not fraud labels.")
    result.add_argument("--api-url", type=api_url, default="http://127.0.0.1:8000")
    result.add_argument("--count", type=int, default=20, help="1-1000 transactions (default: 20)")
    result.add_argument("--interval", type=float, default=1, help="Pause between confirmed sends, 0.1-60 seconds")
    result.add_argument("--seed", type=int, default=42, help="Reproducible synthetic sequence")
    result.add_argument("--run-id", default=None, help="1-40 letters/digits/underscores/hyphens; reuse for replay")
    result.add_argument("--start-step", type=int, default=1, help="Simulated hour; increases every 10 transactions")
    result.add_argument("--scenario", choices=("routine", "mixed"), default="mixed",
                        help="Mixed makes every tenth transaction a large transfer; no fraud label is implied")
    result.add_argument("--dry-run", action="store_true", help="Print payload JSON lines without login or network")
    group = result.add_mutually_exclusive_group()
    group.add_argument("--username", help="Analyst username; password is prompted without echo")
    group.add_argument("--credentials-file", type=Path, help="Private KEY=value file, never executed as shell code")
    result.add_argument("--timeout", type=float, default=10, help="HTTP timeout, 1-60 seconds")
    result.add_argument("--retries", type=int, default=3, help="0-5 extra tries per transaction for network/5xx errors")
    return result


def main(argv: list[str] | None = None) -> int:
    cli = parser()
    args = cli.parse_args(argv)
    args.run_id = args.run_id or uuid.uuid4().hex[:16]
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", args.run_id):
        cli.error("run-id must contain 1-40 letters, digits, underscores or hyphens")
    if not 1 <= args.count <= 1000 or not 1 <= args.start_step <= 2147483647 - (args.count - 1) // 10:
        cli.error("count must be 1-1000 and all generated steps must fit a positive 32-bit integer")
    if not math.isfinite(args.interval) or not 0.1 <= args.interval <= 60:
        cli.error("interval must be 0.1-60 seconds")
    if not math.isfinite(args.timeout) or not 1 <= args.timeout <= 60 or not 0 <= args.retries <= 5:
        cli.error("timeout must be 1-60 seconds and retries 0-5")

    def emit(value: dict) -> None:
        print(json.dumps(value), flush=True)

    report = {"event": "summary", "generator": VERSION, "run_id": args.run_id,
              "seed": args.seed, "scenario": args.scenario, "start_step": args.start_step,
              "requested": args.count, "created": 0, "replayed": 0, "status": "started"}
    print(f"Synthetic demo only. run_id={args.run_id}; seed={args.seed}; scenario={args.scenario}. "
          "Reuse the same run ID and settings to replay safely.", file=sys.stderr)
    rows = transactions(args.run_id, args.seed, args.count, args.start_step, args.scenario)
    if args.dry_run:
        for payload in rows:
            emit(payload)
        return 0
    client = ApiClient(args.api_url, args.timeout, args.retries)
    attempted_login = False
    exit_code = 0
    try:
        if args.credentials_file:
            username, password = credentials(args.credentials_file)
        else:
            username = args.username or input("Analyst username: ")
            password = getpass.getpass("Password: ")
        attempted_login = True
        client.login(username, password)
        send_stream(client, rows, args.interval, report, emit)
        report["status"] = "complete"
    except KeyboardInterrupt:
        report["status"] = "interrupted"
        exit_code = 130
    except (SimulatorError, OSError, EOFError, UnicodeError) as exc:
        report["status"] = "failed"
        print(str(exc) if isinstance(exc, SimulatorError) else "Local input/file error; check credentials and file access", file=sys.stderr)
        exit_code = 1
    finally:
        if attempted_login:
            try:
                client.logout()
            except (SimulatorError, OSError, URLError, HTTPException):
                print("Logout unconfirmed; the server session expires within 8 hours.", file=sys.stderr)
        emit(report)
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
