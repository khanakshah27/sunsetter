import unittest
from datetime import date

from flakewarden.gate import evaluate
from flakewarden.model import Outcome, TestResult
from flakewarden.quarantine import Quarantine

TODAY = date(2026, 1, 1)
FAIL = TestResult("t", Outcome.FAILED)
PASS = TestResult("t", Outcome.PASSED)


class GateTests(unittest.TestCase):
    def test_unknown_failure_blocks(self):
        decision = evaluate([[FAIL]], Quarantine(), TODAY)
        self.assertEqual(decision.blocking, ("t",))
        self.assertFalse(decision.passed)

    def test_quarantined_failure_does_not_block(self):
        q = Quarantine()
        q.add("t", "me", "race", TODAY)
        self.assertTrue(evaluate([[FAIL]], q, TODAY).passed)

    def test_expired_entry_fails_even_when_test_passes(self):
        q = Quarantine()
        q.add("t", "me", "race", TODAY, days=1)
        self.assertFalse(evaluate([[PASS]], q, date(2026, 2, 1)).passed)

    def test_retry_pass_is_not_blocking(self):
        self.assertTrue(evaluate([[FAIL, PASS]], Quarantine(), TODAY).passed)

    def test_pass_in_another_report_does_not_hide_failure(self):
        self.assertFalse(evaluate([[FAIL], [PASS]], Quarantine(), TODAY).passed)


if __name__ == "__main__":
    unittest.main()
