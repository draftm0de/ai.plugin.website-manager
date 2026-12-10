"""R41: pages are named as a visitor sees them, also when a check names the built file."""

import unittest

import website_messages

from tests.support.context import CONTEXT


class PageNames(unittest.TestCase):
    def test_a_built_file_is_named_like_its_page(self):
        for url in ("/", "/index.html"):
            self.assertEqual(
                website_messages.page_name(CONTEXT.texts, "de", url), "Startseite", url
            )
        self.assertEqual(
            website_messages.page_name(CONTEXT.texts, "de", "/404.html"),
            website_messages.page_name(CONTEXT.texts, "de", "/404"),
        )
        self.assertEqual(
            website_messages.page_name(CONTEXT.texts, "de", "/about/index.html"), "Seite /about"
        )

    def test_a_turned_down_problem_is_not_called_fine(self):
        text = website_messages.browser_summary(
            CONTEXT.texts, "de", {"contrast": ["/"]}, {"contrast": 0}, [], {"contrast": 1}
        )
        self.assertIn("das hast du so gelassen", text)
        self.assertNotIn("gut lesbar", text)


if __name__ == "__main__":
    unittest.main()
