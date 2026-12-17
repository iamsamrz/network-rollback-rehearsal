import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from rehearsal import InvalidPlan, main, rehearse, unique_keys


ROOT = Path(__file__).resolve().parents[1]


class RehearsalTests(unittest.TestCase):
    def test_samples_via_cli(self):
        for name, code, status, differences in [
            ("restored", 0, "restored", []),
            ("incomplete", 1, "incomplete", [
                {"key": "switch-demo/vlan-299/enabled", "expected": None, "actual": True}
            ]),
        ]:
            with self.subTest(name=name):
                result = subprocess.run(
                    [sys.executable, "rehearsal.py", f"examples/{name}.json"],
                    cwd=ROOT, capture_output=True, text=True, check=False,
                )
                self.assertEqual(result.returncode, code, result.stderr)
                self.assertEqual(json.loads(result.stdout), {"status": status, "differences": differences})

    def test_changed_type_and_removed_key_are_reported(self):
        plan = {"baseline": {"z": False, "a": 20}, "change": [
            {"key": "z", "before": False, "after": 0},
            {"key": "a", "before": 20, "after": None},
        ], "rollback": []}
        self.assertEqual(rehearse(plan)["differences"], [
            {"key": "a", "expected": 20, "actual": None},
            {"key": "z", "expected": False, "actual": 0},
        ])
        self.assertEqual(plan["baseline"], {"z": False, "a": 20})

    def test_invalid_plans(self):
        for baseline, change, message in [
            ([], [], "baseline"),
            ({"": True}, [], "baseline"),
            ({"x": None}, [], "baseline"),
            ({}, {}, "must be a list"),
            ({}, [None], "requires key"),
            ({}, [{"key": "", "before": None, "after": True}], "nonblank"),
            ({}, [{"key": 5, "before": None, "after": True}], "nonblank"),
            ({}, [{"key": "x", "before": None, "after": []}], "values must"),
            ({"x": False}, [{"key": "x", "before": 0, "after": True}], "precondition failed"),
            ({"x": 2}, [{"key": "x", "before": 3, "after": True}], "precondition failed"),
        ]:
            with self.subTest(message=message), self.assertRaisesRegex(InvalidPlan, message):
                rehearse({"baseline": baseline, "change": change, "rollback": []})
        for plan in ([], {}):
            with self.assertRaisesRegex(InvalidPlan, "plan requires"):
                rehearse(plan)

    def test_stale_rollback_is_rejected(self):
        with self.assertRaisesRegex(InvalidPlan, "rollback step 1"):
            rehearse({"baseline": {"x": "old"}, "change": [
                {"key": "x", "before": "old", "after": "new"}
            ], "rollback": [{"key": "x", "before": "wrong", "after": "old"}]})

    def test_cli_rejects_invalid_files_without_emitting_report(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "test.json"
            for raw, message in [
                (None, "No such file"),
                (b"{", "Expecting"),
                (b'{"baseline":{},"baseline":{}}', "duplicate JSON key"),
                (b"\xff", "decode"),
                (b"[" * 5000, "Invalid rehearsal:"),
            ]:
                if raw is not None:
                    path.write_bytes(raw)
                with contextlib.redirect_stderr(io.StringIO()) as error, contextlib.redirect_stdout(io.StringIO()) as out:
                    self.assertEqual(main([str(path)]), 2)
                self.assertIn(message, error.getvalue())
                self.assertEqual(out.getvalue(), "")

    def test_main_success_and_incomplete(self):
        for name, code in [("restored", 0), ("incomplete", 1)]:
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main([str(ROOT / "examples" / f"{name}.json")]), code)
        self.assertEqual(unique_keys([("k", 1)]), {"k": 1})

    def test_absent_to_absent_is_idempotent(self):
        result = rehearse({"baseline": {}, "change": [
            {"key": "unused", "before": None, "after": None}
        ], "rollback": []})
        self.assertEqual(result, {"status": "restored", "differences": []})
