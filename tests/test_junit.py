import unittest

from flakewarden.junit import ReportError, parse_string
from flakewarden.model import Outcome

REPORT = """<testsuites><testsuite name="s">
  <testcase classname="a.B" name="ok" time="0.5"/>
  <testcase classname="a.B" name="bad"><failure message="boom"/></testcase>
  <testcase name="skip"><skipped/></testcase>
</testsuite></testsuites>"""


class ParseTests(unittest.TestCase):
    def test_reads_outcomes_and_ids(self):
        results = parse_string(REPORT)
        self.assertEqual([r.test_id for r in results], ["a.B::ok", "a.B::bad", "skip"])
        self.assertEqual(
            [r.outcome for r in results],
            [Outcome.PASSED, Outcome.FAILED, Outcome.SKIPPED],
        )
        self.assertEqual(results[0].duration, 0.5)
        self.assertEqual(results[1].message, "boom")

    def test_rejects_broken_xml(self):
        with self.assertRaises(ReportError):
            parse_string("<testsuite>")

    def test_rejects_other_documents(self):
        with self.assertRaises(ReportError):
            parse_string("<html/>")

    def test_rejects_doctype(self):
        with self.assertRaises(ReportError):
            parse_string('<!DOCTYPE x [<!ENTITY a "b">]><testsuite/>')

    def test_surefire_retry_counts_as_failed_attempt(self):
        results = parse_string(
            '<testsuite><testcase name="t"><flakyFailure message="x"/></testcase></testsuite>'
        )
        self.assertEqual([r.outcome for r in results], [Outcome.FAILED, Outcome.PASSED])


if __name__ == "__main__":
    unittest.main()
