import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from simulator.paysim_replay import main, paysim_transactions
from simulator.run import SimulatorError


class PaySimReplayTests(unittest.TestCase):
    def csv(self, content: str) -> Path:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = Path(directory.name) / "sample.csv"
        path.write_text(content, encoding="utf-8")
        return path

    def test_stream_maps_only_online_contract_and_is_resumable(self):
        path = self.csv(
            "step,type,amount,isFraud,isFlaggedFraud\n"
            "1,PAYMENT,10.5,0,0\n"
            "2,TRANSFER,2000,1,0\n"
            "3,CASH_OUT,0,0,0\n"
        )
        rows = list(paysim_transactions(path, run_id="demo", count=2, start_row=2))
        self.assertEqual(rows, [
            {"transaction_id": "paysim-demo-000000002", "step": 2, "type": "TRANSFER", "amount": "2000.00"},
            {"transaction_id": "paysim-demo-000000003", "step": 3, "type": "CASH_OUT", "amount": "0.00"},
        ])
        self.assertTrue(all(set(row) == {"transaction_id", "step", "type", "amount"} for row in rows))

    def test_missing_or_invalid_input_fails_closed(self):
        missing = self.csv("step,type,isFraud\n1,PAYMENT,0\n")
        with self.assertRaisesRegex(ValueError, "missing columns"):
            list(paysim_transactions(missing, run_id="x", count=1))
        invalid = self.csv("step,type,amount\n1,UNKNOWN,1\n")
        with self.assertRaisesRegex(ValueError, "unknown type"):
            list(paysim_transactions(invalid, run_id="x", count=1))
        unsorted = self.csv("step,type,amount\n2,PAYMENT,1\n1,PAYMENT,1\n")
        with self.assertRaisesRegex(ValueError, "ordered"):
            list(paysim_transactions(unsorted, run_id="x", count=2))
        overprecise = self.csv("step,type,amount\n1,PAYMENT,1.001\n")
        with self.assertRaisesRegex(ValueError, "decimal places"):
            list(paysim_transactions(overprecise, run_id="x", count=1))

    def test_dry_run_never_constructs_api_client(self):
        path = self.csv("step,type,amount,isFraud\n1,PAYMENT,1,0\n")
        output = io.StringIO()
        with patch("simulator.paysim_replay.ApiClient") as client, contextlib.redirect_stdout(output):
            self.assertEqual(main([str(path), "--dry-run", "--run-id", "sample", "--count", "1", "--credentials-file", "/missing"]), 0)
            client.assert_not_called()
        self.assertEqual(json.loads(output.getvalue()), {
            "transaction_id": "paysim-sample-000000001", "step": 1,
            "type": "PAYMENT", "amount": "1.00",
        })

    def test_amount_boundaries_without_float_rounding(self):
        path = self.csv("step,type,amount\n2147483647,TRANSFER,99999999999999.99\n")
        rows = list(paysim_transactions(path, run_id="r" * 40, count=1))
        self.assertEqual(rows[0]["amount"], "99999999999999.99")
        self.assertLessEqual(len(rows[0]["transaction_id"]), 64)
        for value in ("NaN", "sNaN", "Infinity", "-0.01", "1.001", "100000000000000", "1e100", "abc", ""):
            with self.subTest(value=value):
                path = self.csv(f"step,type,amount\n1,TRANSFER,{value}\n")
                with self.assertRaises(ValueError):
                    list(paysim_transactions(path, run_id="demo", count=1))

    def test_invalid_steps_headers_and_short_files(self):
        for body in ("0,PAYMENT,1", "2147483648,PAYMENT,1", "1.5,PAYMENT,1", "x,PAYMENT,1",
                     "1,PAYMENT", "1,PAYMENT,1,extra"):
            with self.subTest(body=body):
                with self.assertRaises(ValueError):
                    list(paysim_transactions(self.csv(f"step,type,amount\n{body}\n"), run_id="x", count=1))
        for content in ("", "step,type,amount\n", "step,type,amount,amount\n1,PAYMENT,1,2\n"):
            with self.subTest(content=content), self.assertRaises(ValueError):
                list(paysim_transactions(self.csv(content), run_id="x", count=1))
        path = self.csv("step,type,amount\n1,PAYMENT,1\n")
        with self.assertRaisesRegex(ValueError, "found 1 of 2"):
            list(paysim_transactions(path, run_id="x", count=2))
        with self.assertRaisesRegex(ValueError, "found 0 of 1"):
            list(paysim_transactions(path, run_id="x", count=1, start_row=2))

    def test_resume_preserves_ids_and_checks_time_order_before_slice(self):
        path = self.csv("step,type,amount\n1,PAYMENT,1\n1,DEBIT,2\n2,CASH_IN,3\n")
        full = list(paysim_transactions(path, run_id="x", count=3))
        self.assertEqual(full[:1], list(paysim_transactions(path, run_id="x", count=1)))
        self.assertEqual(full[1:], list(paysim_transactions(path, run_id="x", count=2, start_row=2)))
        path = self.csv("step,type,amount\n2,PAYMENT,1\n1,PAYMENT,2\n")
        with self.assertRaisesRegex(ValueError, "ordered"):
            list(paysim_transactions(path, run_id="x", count=1, start_row=2))

    def test_bad_batch_never_prompts_or_sends_or_prints_partial_dry_run(self):
        path = self.csv("step,type,amount\n1,PAYMENT,1\n2,INVALID,2\n")
        for options in ([], ["--dry-run"]):
            output = io.StringIO()
            with patch("simulator.paysim_replay.ApiClient") as client, patch("builtins.input") as prompt, contextlib.redirect_stdout(output), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(main([str(path), "--count", "2"] + options), 1)
                client.assert_not_called()
                prompt.assert_not_called()
            if options:
                self.assertEqual(output.getvalue(), "")
            else:
                self.assertEqual(json.loads(output.getvalue())["status"], "failed")

    def test_cli_rejects_unsafe_connection_and_pacing_settings(self):
        for options in (["--api-url", "http://remote.example"], ["--api-url", "https://u:p@example.com"],
                        ["--interval", "nan"], ["--interval", "0"], ["--timeout", "inf"], ["--retries", "6"]):
            with self.subTest(options=options), contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                main(["/missing"] + options)
        path = self.csv("step,type,amount\n1,PAYMENT,1\n")
        for settings in ({"count": 0}, {"count": 1001}, {"count": 1, "start_row": 0},
                         {"count": 1, "start_row": 1000000000}, {"count": 1, "run_id": "bad/id"}):
            with self.subTest(settings=settings), self.assertRaises(ValueError):
                list(paysim_transactions(path, **({"run_id": "x"} | settings)))

    def test_partial_failure_and_interrupt_keep_progress_even_if_logout_fails(self):
        path = self.csv("step,type,amount\n1,PAYMENT,1\n2,TRANSFER,2\n")
        for failure, expected_code, expected_status in ((SimulatorError("Session expired"), 1, "failed"),
                                                         (KeyboardInterrupt(), 130, "interrupted")):
            output = io.StringIO()
            with patch("simulator.paysim_replay.ApiClient") as factory, patch("simulator.paysim_replay.credentials", return_value=("demo", "private")), contextlib.redirect_stdout(output), contextlib.redirect_stderr(io.StringIO()):
                factory.return_value.send.side_effect = [(201, {"model_score": 0.25, "decision": None}), failure]
                factory.return_value.logout.side_effect = SimulatorError("unavailable")
                self.assertEqual(main([str(path), "--credentials-file", "ignored", "--count", "2", "--run-id", "demo", "--interval", "0.1"]), expected_code)
                factory.return_value.logout.assert_called_once()
            summary = json.loads(output.getvalue().splitlines()[-1])
            self.assertEqual((summary["status"], summary["created"], summary["replayed"]), (expected_status, 1, 0))
            self.assertEqual(summary["current_transaction_id"], "paysim-demo-000000002")

    def test_login_failure_still_attempts_logout_and_emits_summary(self):
        path = self.csv("step,type,amount\n1,PAYMENT,1\n")
        output = io.StringIO()
        with patch("simulator.paysim_replay.ApiClient") as factory, patch("simulator.paysim_replay.credentials", return_value=("demo", "private")), contextlib.redirect_stdout(output), contextlib.redirect_stderr(io.StringIO()):
            factory.return_value.login.side_effect = SimulatorError("An analyst account is required")
            self.assertEqual(main([str(path), "--count", "1", "--credentials-file", "ignored"]), 1)
            factory.return_value.logout.assert_called_once()
            factory.return_value.send.assert_not_called()
        self.assertEqual(json.loads(output.getvalue())["status"], "failed")


if __name__ == "__main__":
    unittest.main()
