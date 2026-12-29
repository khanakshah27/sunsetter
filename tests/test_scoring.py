import unittest

from flakewarden.scoring import Verdict, analyze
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


if __name__ == "__main__":
    unittest.main()
