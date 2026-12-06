import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from reviewer.llm import OfflineReviewer
from reviewer.report import review_diff
from reviewer.rules import check_diff, parse_diff

SAMPLE = open(os.path.join(os.path.dirname(__file__), "..", "samples", "sample.diff")).read()


class ParseTest(unittest.TestCase):
    def test_files_and_lines(self):
        parsed = parse_diff(SAMPLE)
        self.assertIn("app/payments.py", parsed)
        self.assertTrue(any("api_key" in text for _, text in parsed["app/payments.py"]))


class RulesTest(unittest.TestCase):
    def setUp(self):
        self.findings = check_diff(SAMPLE)

    def test_secret_flagged_high(self):
        self.assertTrue(any(f.severity == "high" and "secret" in f.message for f in self.findings))

    def test_debug_print_flagged(self):
        self.assertTrue(any("print" in f.message for f in self.findings))


class FullReviewTest(unittest.TestCase):
    def test_offline_pass_adds_swallowed_exception(self):
        findings = review_diff(SAMPLE, OfflineReviewer())
        self.assertTrue(any("exception" in f.message for f in findings))

    def test_clean_diff_has_no_findings(self):
        clean = ("diff --git a/a.py b/a.py\n--- a/a.py\n+++ b/a.py\n"
                 "@@ -1,1 +1,2 @@\n x = 1\n+y = 2\n")
        self.assertEqual(review_diff(clean, OfflineReviewer()), [])


if __name__ == "__main__":
    unittest.main()
