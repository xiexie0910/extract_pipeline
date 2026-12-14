import json
import sqlite3
import unittest
from unittest.mock import patch

from benchmark import EVAL, document, main


class BenchmarkTests(unittest.TestCase):
    def test_split_by_vendor_and_hash_pins(self):
        groups = {}
        for case in json.loads((EVAL / "payments.json").read_text()):
            self.assertEqual(case["split"], groups.setdefault(case["group"], case["split"]))
            document(case, "payments", False)
        self.assertEqual(set(groups.values()), {"dev", "test"})
        with self.assertRaises(SystemExit):
            document(dict(case, sha256="bad"), "payments", False)

    def test_scoring_does_not_substitute_corrected_value(self):
        from benchmark import evaluate, save

        case = json.loads((EVAL / "local.json").read_text())[2]
        metrics = evaluate(case, "local", document(case, "local", False))
        with sqlite3.connect(":memory:") as db, patch("builtins.print"):
            save(db, "local", [(case, metrics)], "test")
            result = json.loads(db.execute("SELECT measured FROM results").fetchone()[0])
            self.assertEqual(result["printed"], "150.00")
            self.assertEqual(result["computed"], "115.00")
            self.assertIsNone(result["accepted"])

    def test_public_does_not_allow_remote_review(self):
        with (
            patch("sys.argv", ["benchmark.py", "invoice_probe", "--consent-gemini"]),
            patch("sys.stderr"),
            self.assertRaises(SystemExit),
        ):
            main()

    def test_mock_comparison_uses_same_cases(self):
        with (
            patch("sys.argv", ["benchmark.py", "payments", "--db", ":memory:", "--consent-gemini"]),
            patch("builtins.print"),
            patch("benchmark.save") as save,
            patch("review.review", return_value={"suggestions": [], "model": "mock"}) as provider,
        ):
            main()
            self.assertEqual(provider.call_count, 3)
            control, combined = [call.args[2] for call in save.call_args_list]
            self.assertEqual([c for c, m in control], [c for c, m in combined])
            self.assertEqual([m["issue"] for c, m in control], [False, False, True])
            self.assertTrue(all(m["model"] == "mock" for c, m in combined))
