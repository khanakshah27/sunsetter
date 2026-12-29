import tempfile
import unittest
from datetime import date
from pathlib import Path

from flakewarden.quarantine import Quarantine

TODAY = date(2026, 1, 1)


class QuarantineTests(unittest.TestCase):
    def test_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "q.json"
            original = Quarantine()
            original.add("t", "me", "race", TODAY)
            original.save(path)
            self.assertEqual(Quarantine.load(path).entries, original.entries)

    def test_expiry_is_exclusive_of_last_day(self):
        q = Quarantine()
        q.add("t", "me", "race", TODAY, days=1)
        self.assertEqual(q.expired(date(2026, 1, 2)), [])
        self.assertEqual(len(q.expired(date(2026, 1, 3))), 1)

    def test_missing_file_is_empty(self):
        self.assertEqual(Quarantine.load(Path("/nonexistent/q.json")).entries, {})


if __name__ == "__main__":
    unittest.main()
