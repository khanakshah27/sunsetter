import unittest

from flakewarden.model import Outcome, TestResult
from flakewarden.scoring import Verdict, analyze, wilson_lower_bound
from flakewarden.store import Store
from tests.helpers import history


def verdict(*runs):
    with history(*runs) as store:
        [stats] = analyze(store.records())
    return stats


class ScoringTests(unittest.TestCase):
    def test_same_commit_pass_and_fail_is_flaky(self):
        self.assertEqual(verdict("a:F", "a:P").verdict, Verdict.FLAKY)

    def test_persistent_failure_is_broken_not_flaky(self):
        self.assertEqual(verdict("a:P", "b:F", "c:F").verdict, Verdict.BROKEN)

    def test_fixed_test_is_stable(self):
        self.assertEqual(verdict("a:F", "b:P").verdict, Verdict.STABLE)

    def test_skips_are_ignored(self):
        self.assertEqual(verdict("a:P", "a:S").attempts, 1)

    def test_more_evidence_ranks_higher(self):
        self.assertGreater(wilson_lower_bound(50, 100), wilson_lower_bound(1, 2))
        self.assertEqual(wilson_lower_bound(0, 0), 0.0)

    def test_platform_specific_failure_is_not_flaky(self):
        with Store() as store:
            store.add_run("1", "a", [TestResult("t", Outcome.FAILED)], environment="windows")
            store.add_run("2", "a", [TestResult("t", Outcome.PASSED)], environment="linux")
            [stats] = analyze(store.records())
        self.assertEqual(stats.verdict, Verdict.BROKEN)


if __name__ == "__main__":
    unittest.main()
