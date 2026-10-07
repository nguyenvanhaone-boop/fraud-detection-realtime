import contextlib
import io
import json
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import Mock, patch
from urllib.error import URLError

from simulator.run import ApiClient, SimulatorError, api_url, credentials, main, send_stream, transactions


def row():
    return next(transactions("test", 42, 1, 1, "mixed"))


def success(payload=None):
    return {"transaction": payload or row(), "model_score": 0.25, "decision": None}


class GeneratorTests(unittest.TestCase):
    def test_repeatable_prefix_ids_and_chronological_steps(self):
        rows = list(transactions("lesson", 42, 25, 7, "mixed"))
        self.assertEqual(rows[:10], list(transactions("lesson", 42, 10, 7, "mixed")))
        self.assertEqual(len({r["transaction_id"] for r in rows}), 25)
        self.assertEqual([r["step"] for r in rows], [7] * 10 + [8] * 10 + [9] * 5)
        self.assertNotEqual(rows, list(transactions("lesson", 43, 25, 7, "mixed")))
        for item in rows:
            self.assertEqual(set(item), {"transaction_id", "step", "type", "amount"})
            self.assertRegex(item["amount"], r"^\d+\.\d{2}$")
        self.assertEqual(rows[9]["type"], "TRANSFER")
        self.assertGreaterEqual(float(rows[9]["amount"]), 1000000)

    def test_dry_run_never_logs_in_or_reads_credentials(self):
        out = io.StringIO()
        with patch("simulator.run.ApiClient") as client, contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main(["--dry-run", "--run-id", "preview", "--count", "2", "--credentials-file", "/missing"]), 0)
            client.assert_not_called()
        self.assertEqual(len(out.getvalue().splitlines()), 2)
        self.assertEqual(json.loads(out.getvalue().splitlines()[0])["transaction_id"], "sim-preview-000001")

    def test_invalid_arguments_fail_before_network(self):
        for args in [["--count", "0"], ["--count", "1001"], ["--interval", "nan"], ["--interval", "0"],
                     ["--timeout", "inf"], ["--retries", "6"], ["--run-id", "x/y"],
                     ["--count", "11", "--start-step", "2147483647"]]:
            with self.subTest(args=args), contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                main(args + ["--dry-run"])


class ClientTests(unittest.TestCase):
    def test_simulated_decisions_require_policy_and_are_reported(self):
        for decision in ("APPROVE", "REVIEW", "BLOCK_SIMULATED"):
            client = ApiClient("http://localhost:8000")
            body = {**success(), "decision": decision}
            client.request = Mock(return_value=(201, body))
            with self.assertRaises(SimulatorError):
                client.send(row())
            body["decision_policy"] = {"mode": "demo", "simulated": True}
            self.assertEqual(client.send(row())[1]["decision"], decision)
            emit = Mock()
            send_stream(client, iter([row()]), 0.1, {"created": 0, "replayed": 0}, emit)
            self.assertEqual(emit.call_args.args[0]["decision"], decision)

    def test_retry_network_and_server_errors_then_accept_replay(self):
        client = ApiClient("http://127.0.0.1:8000", sleep=Mock())
        client.request = Mock(side_effect=[URLError("private transport detail"), (503, {}), (200, success())])
        self.assertEqual(client.send(row())[0], 200)
        self.assertEqual(client.request.call_count, 3)
        self.assertTrue(all(call.args == ("/api/transactions", row()) for call in client.request.call_args_list))
        self.assertEqual([call.args[0] for call in client.sleep.call_args_list], [1, 2])

    def test_permanent_errors_stop_without_retry(self):
        for status in (301, 401, 403, 409, 422, 429):
            with self.subTest(status=status):
                client = ApiClient("http://localhost:8000", sleep=Mock())
                client.request = Mock(return_value=(status, {}))
                with self.assertRaises(SimulatorError):
                    client.send(row())
                self.assertEqual(client.request.call_count, 1)
                client.sleep.assert_not_called()

    def test_exhaustion_does_not_claim_delivery(self):
        client = ApiClient("http://localhost:8000", retries=2, sleep=Mock())
        client.request = Mock(side_effect=TimeoutError("private data"))
        with self.assertRaisesRegex(SimulatorError, "result may be saved"):
            client.send(row())
        self.assertEqual(client.request.call_count, 3)

    def test_wrong_or_invalid_success_is_rejected(self):
        for body in [{}, {**success(), "decision": "BLOCK"}, {**success(), "model_score": float("nan")},
                     {**success(), "model_score": True}, {**success(), "transaction": {**row(), "amount": "1.00"}}]:
            client = ApiClient("http://localhost:8000")
            client.request = Mock(return_value=(201, body))
            with self.assertRaises(SimulatorError):
                client.send(row())

    def test_viewer_cannot_start_stream(self):
        client = ApiClient("http://localhost:8000")
        client.request = Mock(return_value=(200, {"role": "viewer"}))
        with self.assertRaisesRegex(SimulatorError, "analyst account"):
            client.login("viewer", "test-password")

    def test_stream_counts_and_spacing(self):
        rows = list(transactions("test", 42, 2, 1, "mixed"))
        client = Mock()
        client.send.side_effect = [(201, success(rows[0])), (200, success(rows[1]))]
        report = {"created": 0, "replayed": 0}
        sleep, emit = Mock(), Mock()
        send_stream(client, iter(rows), 0.5, report, emit, sleep)
        self.assertEqual((report["created"], report["replayed"]), (1, 1))
        sleep.assert_called_once_with(0.5)
        self.assertEqual(emit.call_count, 2)

    def test_cli_failure_reports_partial_progress_and_logs_out(self):
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory) / "credentials"
            file.write_text("ANALYST_USERNAME=demo\nANALYST_PASSWORD=secret-test-password\n")
            file.chmod(0o600)
            out, err = io.StringIO(), io.StringIO()
            with patch("simulator.run.ApiClient") as factory, contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                factory.return_value.send.side_effect = [(201, success()), SimulatorError("Session expired")]
                with patch("simulator.run.time.sleep"):
                    code = main(["--credentials-file", str(file), "--run-id", "test", "--count", "2", "--interval", "0.1"])
                factory.return_value.logout.assert_called_once()
            summary = json.loads(out.getvalue().splitlines()[-1])
            self.assertEqual(code, 1)
            self.assertEqual((summary["status"], summary["created"]), ("failed", 1))
            self.assertEqual(summary["current_transaction_id"], "sim-test-000002")
            self.assertNotIn("secret-test-password", out.getvalue() + err.getvalue())


class ConfigurationTests(unittest.TestCase):
    def test_url_rejects_plaintext_remote_and_embedded_credentials(self):
        import argparse
        for value in ["http://example.com", "https://u:p@example.com", "https://example.com/path", "https://example.com?token=x", "http://localhost:bad"]:
            with self.subTest(value=value), self.assertRaises(argparse.ArgumentTypeError):
                api_url(value)
        self.assertEqual(api_url("http://127.0.0.1:8000/"), "http://127.0.0.1:8000")
        self.assertEqual(api_url("https://demo.example.com"), "https://demo.example.com")

    def test_private_credential_file_is_parsed_without_shell_evaluation(self):
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory) / "credentials"
            file.write_text("# comment\nANALYST_USERNAME=demo\nANALYST_PASSWORD=$(do-not-execute)=x\n")
            file.chmod(0o600)
            self.assertEqual(credentials(file), ("demo", "$(do-not-execute)=x"))
            file.chmod(0o644)
            with self.assertRaisesRegex(SimulatorError, "chmod 600"):
                credentials(file)


class TransportTests(unittest.TestCase):
    """HTTP integration against an isolated fake API; no real accounts or database."""

    def test_cookie_header_replay_logout_and_redirect_guard(self):
        requests = []
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                requests.append((self.path, payload, dict(self.headers)))
                if self.path == "/api/auth/login":
                    self.send_response(200)
                    self.send_header("Set-Cookie", "fraud_session=test-token; HttpOnly; Path=/")
                    result = {"role": "analyst", "username": "demo"}
                elif self.path == "/redirect":
                    self.send_response(307)
                    self.send_header("Location", "/unexpected-target")
                    result = {}
                elif self.path == "/api/auth/logout":
                    self.send_response(200)
                    result = {"status": "logged_out"}
                else:
                    self.send_response(200)
                    result = success(payload)
                self.end_headers()
                self.wfile.write(json.dumps(result).encode())

        with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                client = ApiClient(f"http://127.0.0.1:{server.server_port}")
                client.login("demo", "test-password")
                self.assertEqual(client.send(row())[0], 200)
                self.assertEqual(client.request("/redirect", {})[0], 307)
                client.logout()
            finally:
                server.shutdown()
                thread.join()
        self.assertEqual([r[0] for r in requests], ["/api/auth/login", "/api/transactions", "/redirect", "/api/auth/logout"])
        self.assertIn("fraud_session=test-token", requests[1][2]["Cookie"])
        self.assertEqual(requests[1][2]["X-Requested-With"], "FraudShield")


if __name__ == "__main__":
    unittest.main()
