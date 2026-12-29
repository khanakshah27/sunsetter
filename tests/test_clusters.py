import unittest

from flakewarden.clusters import cluster_failures
from flakewarden.model import Outcome, TestResult
from flakewarden.store import Store


class ClusterTests(unittest.TestCase):
    def test_groups_tests_failing_the_same_way(self):
        with Store() as store:
            store.add_run("1", "a", [
                TestResult("x", Outcome.FAILED, message="db timeout after 5s"),
                TestResult("y", Outcome.ERROR, message="db timeout after 9s"),
                TestResult("z", Outcome.FAILED, message="assert 1 == 2"),
            ])
            [cluster] = cluster_failures(store.records())
        self.assertEqual(cluster.tests, ("x", "y"))
        self.assertEqual(cluster.count, 2)


if __name__ == "__main__":
    unittest.main()
