import tempfile
import unittest
from datetime import date
from pathlib import Path

from flakewarden.quarantine import Quarantine, QuarantineError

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

    def test_rejects_invalid_entries(self):
        for args in (("", "r", 1), ("me", " ", 1), ("me", "r", 0), ("me", "r", 365)):
            with self.subTest(args=args), self.assertRaises(QuarantineError):
                Quarantine().add("t", args[0], args[1], TODAY, days=args[2])

    def test_corrupt_file_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "q.json"
            path.write_text('{"tests": [{}]}')
            with self.assertRaises(QuarantineError):
                Quarantine.load(path)

    def test_expiring_excludes_expired_and_distant_entries(self):
        q = Quarantine()
        for name, days in (("soon", 2), ("later", 30)):
            q.add(name, "me", "r", TODAY, days=days)
        self.assertEqual([e.test_id for e in q.expiring(TODAY)], ["soon"])
        self.assertEqual(q.expiring(date(2026, 1, 10)), [])

    def test_renewals_are_limited_unless_forced(self):
        q = Quarantine()
        for _ in range(3):
            q.add("t", "me", "r", TODAY)
        with self.assertRaises(QuarantineError):
            q.add("t", "me", "r", TODAY)
        self.assertEqual(q.add("t", "me", "r", TODAY, force=True).renewals, 3)


if __name__ == "__main__":
    unittest.main()
