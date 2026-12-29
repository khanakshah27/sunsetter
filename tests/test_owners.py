import unittest

from flakewarden.owners import owner_for, parse

RULES = parse("""
* @all
/tests/api/ @api   # API team
*_db.py @data
""")


class OwnerTests(unittest.TestCase):
    def test_last_match_wins(self):
        self.assertEqual(owner_for("tests/api/test_users.py", RULES), "@api")
        self.assertEqual(owner_for("tests/api/test_db.py", RULES), "@data")

    def test_fallback_and_missing_path(self):
        self.assertEqual(owner_for("src/x.py", RULES), "@all")
        self.assertIsNone(owner_for("", RULES))

    def test_windows_separators(self):
        self.assertEqual(owner_for("tests\\api\\test_users.py", RULES), "@api")


if __name__ == "__main__":
    unittest.main()
