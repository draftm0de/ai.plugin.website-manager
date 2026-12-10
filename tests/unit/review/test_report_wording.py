"""R37, R41: every criterion of the review has plain wording in both languages."""

import unittest

import findings
import run_report


class Wording(unittest.TestCase):
    def test_every_criterion_has_plain_wording_in_both_languages(self):
        self.assertEqual(set(run_report.PLAIN), set(findings.CATALOG))
        for wording in [*run_report.PLAIN.values(), run_report.PLAIN_UNCLASSIFIED]:
            for what, todo in wording.values():
                self.assertTrue(what and todo)
                self.assertNotRegex(
                    what + todo, r"<|aria-|\balt\b|tabindex|canonical|Meta|h1|CSS|rem\b"
                )


if __name__ == "__main__":
    unittest.main()
