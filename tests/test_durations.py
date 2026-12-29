import unittest

from flakewarden.durations import find_slowdowns
from flakewarden.model import Outcome, TestResult
from flakewarden.store import Store


def timed(*durations):
    store = Store()
    for i, seconds in enumerate(durations):
        store.add_run(str(i), str(i), [TestResult("t", Outcome.PASSED, seconds)])
    return store


class DurationTests(unittest.TestCase):
    def test_reports_large_slowdown(self):
        with timed(1, 1, 1, 5, 5) as store:
            [slow] = find_slowdowns(store.records(), window=2)
        self.assertEqual((slow.before, slow.after), (1, 5))

    def test_ignores_tiny_absolute_changes(self):
        with timed(0.01, 0.01, 0.05, 0.05) as store:
            self.assertEqual(find_slowdowns(store.records(), window=2), [])

    def test_needs_enough_history(self):
        with timed(1, 9) as store:
            self.assertEqual(find_slowdowns(store.records(), window=2), [])


if __name__ == "__main__":
    unittest.main()
