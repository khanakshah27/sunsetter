import unittest
from datetime import date

from flakewarden.quarantine import Quarantine
from flakewarden.release import ready_to_release
from tests.helpers import history


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        self.quarantine = Quarantine()
        self.quarantine.add("t", "me", "race", date(2026, 1, 1))

    def ready(self, *runs):
        with history(*runs) as store:
            return ready_to_release(store.records(), self.quarantine, streak=2)

    def test_streak_of_passes_is_ready(self):
        self.assertEqual(self.ready("a:F", "b:P", "c:P"), ["t"])

    def test_recent_failure_resets_streak(self):
        self.assertEqual(self.ready("a:P", "b:P", "c:F", "d:P"), [])

    def test_skips_do_not_count(self):
        self.assertEqual(self.ready("a:P", "b:S"), [])


if __name__ == "__main__":
    unittest.main()
