"""R7: which parts of a text count as secret and are redacted. Fictional values."""

import unittest

from site_common.redact import redact


class Redaction(unittest.TestCase):
    # (line, every fragment of the fictional secret that must be gone)
    CASES = [
        ("TOKEN=abc123", ["abc123"]),
        ("NPM_TOKEN: abc123", ["abc123"]),
        ("api_key=abc123", ["abc123"]),
        ("Authorization: Bearer fake-token-123", ["Bearer", "fake-token-123", "fake", "token-123"]),
        ("authorization: Basic ZmFrZTpmYWtl", ["Basic", "ZmFrZTpmYWtl"]),
        ("Proxy-Authorization: Bearer fake proxy tok", ["Bearer", "fake", "proxy", "tok"]),
        ('PASSWORD="first second"', ["first", "second"]),
        ("PASSWORD='first second third'", ["first", "second", "third"]),
        ('password = "alpha  beta"', ["alpha", "beta"]),
        ("PASSWORD=first second", ["first", "second"]),
        (r'PASSWORD="first \"second\" third"', ["first", "second", "third"]),
        (r"SECRET='it\'s one two'", ["one", "two"]),
        ('{"client_secret": "alpha beta", "x": 1}', ["alpha", "beta"]),
        ('{"password": "a\\"b c"}', ["b c"]),
        ('PASSWORD="unclosed one two', ["unclosed", "one", "two"]),
        ("SECRET='unclosed one two", ["unclosed", "one", "two"]),
        ('"auth_token": "alpha beta', ["alpha", "beta"]),
        ("export MY_AUTH_HEADER=abc123", ["abc123"]),
        ("DB_PASSWD:abc123", ["abc123"]),
    ]

    def test_known_secret_fields_lose_every_part_of_their_value(self):
        for line, fragments in self.CASES:
            out = redact(f"before\n{line}\nafter")
            for fragment in fragments:
                self.assertNotIn(fragment, out, (line, fragment))
            self.assertIn("<redacted>", out, line)
            self.assertTrue(
                out.startswith("before\n") and out.endswith("\nafter"), line
            )  # neighbouring lines stay

    def test_two_fields_on_one_line_and_in_json_are_both_redacted(self):
        out = redact('{"token": "one two", "next_password": "three four", "keep": "ok"}')
        for fragment in ("one", "two", "three", "four"):
            self.assertNotIn(fragment, out)
        self.assertIn('"keep": "ok"', out)

    def test_ordinary_diagnostics_stay(self):
        text = (
            "build exploded: Cannot find module './x' (src/pages/index.astro:12)\nlast line: nobody"
        )
        self.assertEqual(redact(text), text)

    def test_the_rest_of_a_line_after_an_unquoted_value_is_dropped_on_purpose(self):
        self.assertEqual(redact("TOKEN=abc then more text"), "TOKEN=<redacted>")


if __name__ == "__main__":
    unittest.main()
