import sqlite3
import unittest

from flakewarden.model import Outcome, TestResult
from flakewarden.store import Store


class StoreTests(unittest.TestCase):
    def test_round_trip(self):
        with Store() as store:
            store.add_run("1", "abc", [TestResult("t", Outcome.FAILED, 1.5, "boom")])
            [record] = store.records()
        self.assertEqual((record.commit, record.test_id, record.outcome), ("abc", "t", Outcome.FAILED))
        self.assertTrue(record.fingerprint)

    def test_branch_filter(self):
        with Store() as store:
            store.add_run("1", "a", [TestResult("t", Outcome.PASSED)], branch="main")
            store.add_run("2", "b", [TestResult("t", Outcome.PASSED)], branch="dev")
            self.assertEqual([r.commit for r in store.records(branch="main")], ["a"])

    def test_duplicate_run_key_is_rejected(self):
        with Store() as store:
            store.add_run("1", "a", [])
            with self.assertRaises(sqlite3.IntegrityError):
                store.add_run("1", "a", [])

    def test_prune_keeps_newest_runs(self):
        with Store() as store:
            for key in "123":
                store.add_run(key, key, [TestResult("t", Outcome.PASSED)])
            self.assertEqual(store.prune(1), 2)
            self.assertEqual([r.commit for r in store.records()], ["3"])


if __name__ == "__main__":
    unittest.main()
