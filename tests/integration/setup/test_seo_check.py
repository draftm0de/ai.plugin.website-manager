"""The shipped SEO check of a new site, with and without a domain: the site comes from the real `setup` (fake runner), `dist/` is a
fictional hand-written build that carries the head tags the template layout emits. Runs `node` on the site's own script copy;
no npm, no Astro, no network. Without `node` the tests are skipped, never passed."""

import shutil
import subprocess
import unittest

from tests.support import setup_helpers as h

NODE = shutil.which("node")
DOMAIN = "club.test"
DESCRIPTION = (
    "Fixture club welcomes new players every week with training, matches and a friendly team."
)


def page(title, domain=None, noindex=False, omit=()):
    tags = {"og:type": "website", "og:title": title, "og:description": DESCRIPTION}
    head = [
        f"<title>{title}</title>",
        f'<meta name="description" content="{DESCRIPTION if not noindex else title + ". " + DESCRIPTION}">',
        '<meta name="viewport" content="width=device-width,initial-scale=1">',
        '<meta name="twitter:card" content="summary_large_image">',
    ]
    if noindex:
        head.append('<meta name="robots" content="noindex">')
    if domain:  # BaseLayout.astro emits these only with a configured domain
        head.append(f'<link rel="canonical" href="https://{domain}/">')
        tags.update(
            {"og:url": f"https://{domain}/", "og:image": f"https://{domain}/assets/og-default.png"}
        )
    head += [
        f'<meta property="{name}" content="{value}">'
        for name, value in tags.items()
        if name not in omit
    ]
    return f'<!doctype html><html lang="en"><head>{"".join(head)}</head><body><h1>{title}</h1></body></html>\n'


@unittest.skipUnless(NODE, "NOT RUN: node is not installed")
class SeoCheck(unittest.TestCase):
    def build(self, domain=None, omit=()):
        root = h.repo()
        self.addCleanup(shutil.rmtree, root, True)
        extra = {"domain": domain} if domain else {}
        result = h.static_setup.execute(h.opts("create", "club", root, **extra), h.FakeRunner())
        self.assertEqual(result["exit"], 0, result)
        site = root / "sites" / "club"
        dist = site / "dist"
        dist.mkdir()
        (dist / "index.html").write_text(page("Fixture club home page", domain, omit=omit))
        (dist / "404.html").write_text(page("Page not found here", domain, noindex=True, omit=omit))
        (dist / "robots.txt").write_text("User-agent: *\nAllow: /\n")
        loc = f"<url><loc>https://{domain}/</loc></url>" if domain else ""
        (dist / "sitemap.xml").write_text(f'<?xml version="1.0"?><urlset>{loc}</urlset>\n')
        return subprocess.run(
            [NODE, "scripts/seo-check.mjs"], cwd=site, capture_output=True, text=True
        )

    def test_a_new_site_without_a_domain_passes_its_own_check(self):
        p = self.build()
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("no domain configured", p.stdout)

    def test_a_site_with_a_domain_and_all_tags_passes(self):
        p = self.build(DOMAIN)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)

    def test_with_a_domain_the_address_tags_stay_required(self):
        p = self.build(DOMAIN, omit=("og:url", "og:image"))
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        self.assertIn("missing og:url", p.stdout)
        self.assertIn("missing og:image", p.stdout)

    def test_without_a_domain_the_other_tags_stay_required(self):
        p = self.build(omit=("og:title",))
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        self.assertIn("missing og:title", p.stdout)


if __name__ == "__main__":
    unittest.main()
