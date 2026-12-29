import contextlib
import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from flakewarden.cli import main

FIXTURES = Path(__file__).parent / "fixtures"
PAYMENT = "shop.Checkout::test_payment"


class CliTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(tmp.name)

    def run_cli(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = main(list(args))
        return code, out.getvalue()

    def ingest(self, fixture, key):
        return self.run_cli("ingest", str(FIXTURES / fixture), "--commit", "abc", "--run-key", key)

    def test_flaky_test_is_reported_then_quarantined(self):
        self.ingest("fail.xml", "1")
        self.ingest("pass.xml", "2")
        self.assertIn(f"FLAKY (1)\n  {PAYMENT}", self.run_cli("report")[1])

        report = str(FIXTURES / "fail.xml")
        self.assertEqual(self.run_cli("gate", report)[0], 1)
        self.run_cli("quarantine", "add", PAYMENT, "--owner", "@pay", "--reason", "slow gateway")
        code, output = self.run_cli("gate", report)
        self.assertEqual(code, 0)
        self.assertIn("owner @pay", output)
        self.assertIn("@pay", self.run_cli("quarantine", "list")[1])
        self.assertEqual(self.run_cli("quarantine", "remove", PAYMENT)[0], 0)

    def test_owner_comes_from_codeowners(self):
        Path("CODEOWNERS").write_text("tests/ @qa\n")
        self.ingest("fail.xml", "1")
        _, output = self.run_cli("quarantine", "add", PAYMENT, "--reason", "r")
        self.assertIn("owner @qa", output)

    def test_repeated_run_key_is_ignored(self):
        self.ingest("pass.xml", "1")
        code, output = self.ingest("pass.xml", "1")
        self.assertEqual(code, 0)
        self.assertIn("already recorded", output)

    def test_missing_report_is_a_usage_error(self):
        self.assertEqual(self.run_cli("gate", "nope.xml")[0], 2)

    def test_empty_report_does_not_pass_the_gate(self):
        Path("empty.xml").write_text("<testsuite/>")
        self.assertEqual(self.run_cli("gate", "empty.xml")[0], 2)

    def test_report_can_append_to_a_file(self):
        self.ingest("pass.xml", "1")
        self.run_cli("report", "--format", "markdown", "--output", "summary.md")
        self.assertIn("2 tests analysed", Path("summary.md").read_text())

    def test_corrupt_database_is_reported_without_a_traceback(self):
        Path("flakewarden.toml").write_text("database = 'bad.db'\n")
        Path("bad.db").write_text("not a database" * 100)
        code, output = self.run_cli("report")
        self.assertEqual(code, 2)
        self.assertIn("not a database", output)

    def test_blank_commit_is_rejected(self):
        code, _ = self.run_cli("ingest", str(FIXTURES / "pass.xml"), "--commit", " ")
        self.assertEqual(code, 2)

    def test_history_shows_attempts(self):
        self.ingest("fail.xml", "1")
        self.assertIn("gateway timeout", self.run_cli("history", PAYMENT)[1])
        self.assertEqual(self.run_cli("history", "nope")[0], 2)

    def test_gate_warns_before_an_entry_expires(self):
        self.run_cli("quarantine", "add", PAYMENT, "--owner", "@pay", "--reason", "r", "--days", "1")
        code, output = self.run_cli("gate", str(FIXTURES / "pass.xml"))
        self.assertEqual(code, 0)
        self.assertIn("expiring soon", output)

    def test_force_renews_past_the_limit(self):
        add = ("quarantine", "add", PAYMENT, "--owner", "@pay", "--reason", "r")
        codes = [self.run_cli(*add)[0] for _ in range(4)]
        self.assertEqual(codes, [0, 0, 0, 2])
        self.assertEqual(self.run_cli(*add, "--force")[0], 0)

    def test_blocking_failures_are_annotated_on_github(self):
        with patch.dict(os.environ, {"GITHUB_ACTIONS": "true"}):
            _, output = self.run_cli("gate", str(FIXTURES / "fail.xml"))
        self.assertIn("::error title=shop.Checkout%3A%3Atest_payment::", output)

    def test_quarantining_an_unknown_test_warns(self):
        self.ingest("pass.xml", "1")
        _, output = self.run_cli("quarantine", "add", "typo", "--owner", "@a", "--reason", "r")
        self.assertIn("no recorded history", output)


if __name__ == "__main__":
    unittest.main()
