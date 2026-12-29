import unittest

from flakewarden.history import timeline
from tests.helpers import history


class TimelineTests(unittest.TestCase):
    def test_shows_latest_attempts_with_failure_messages(self):
        with history("a:P", "b:F", "c:P") as store:
            lines = timeline(store.records(), "t", limit=2)
        self.assertEqual(len(lines), 2)
        self.assertIn("boom", lines[0])
        self.assertTrue(lines[1].startswith("c  passed"))

    def test_unknown_test_is_empty(self):
        with history("a:P") as store:
            self.assertEqual(timeline(store.records(), "nope"), [])


if __name__ == "__main__":
    unittest.main()
