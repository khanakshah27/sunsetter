import unittest

from flakewarden.fingerprint import fingerprint, normalize


class FingerprintTests(unittest.TestCase):
    def test_volatile_values_do_not_change_fingerprint(self):
        a = "timeout after 30s at 0xdeadbeef on 2026-01-02T10:00:00Z /tmp/abc/x"
        b = "timeout after 45s at 0x1234 on 2026-03-04T11:11:11Z /tmp/zzz/y"
        self.assertEqual(fingerprint(a), fingerprint(b))

    def test_different_errors_differ(self):
        self.assertNotEqual(fingerprint("connection refused"), fingerprint("assert failed"))

    def test_uuid_is_replaced(self):
        self.assertEqual(normalize("id 123e4567-e89b-12d3-a456-426614174000"), "id <uuid>")


if __name__ == "__main__":
    unittest.main()
