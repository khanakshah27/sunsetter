import json
import unittest

from flakewarden.report import Report, to_json, to_markdown, to_text
from flakewarden.scoring import TestStats, Verdict

STATS = [TestStats("a|<img>@team", Verdict.FLAKY, 4, 2, 1, 0.2)]


class ReportTests(unittest.TestCase):
    def test_text_lists_flaky_tests(self):
        self.assertIn("2/4 attempts failed", to_text(Report(STATS)))

    def test_markdown_escapes_untrusted_names(self):
        output = to_markdown(Report(STATS))
        self.assertIn("a\\|&lt;img&gt;&#64;team", output)
        self.assertNotIn("<img>", output)

    def test_json_is_parseable(self):
        self.assertEqual(json.loads(to_json(Report(STATS)))["tests"][0]["verdict"], "flaky")


if __name__ == "__main__":
    unittest.main()
