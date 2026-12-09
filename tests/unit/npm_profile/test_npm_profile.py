"""R19: the profile for real-tool tests is isolated (deterministic logic; no npm and no other process is started here)."""

import tempfile
import unittest
from pathlib import Path

from tests.support import npm_profile

INHERITED = {
    "PATH": "/usr/bin",
    "HOME": "/fictional/person",
    "npm_config_cache": "/fictional/person/.npm",
    "NPM_CONFIG_REGISTRY": "https://registry.invalid",
    "npm_config__auth": "fictional",
    "NPM_TOKEN": "fictional",
    "NODE_AUTH_TOKEN": "fictional",
    "NODE_OPTIONS": "--require /fictional/hook.js",
    "XDG_CONFIG_HOME": "/fictional/xdg",
}


class IsolatedProfile(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        self.env = npm_profile.isolated_environment(self.base, INHERITED)

    def test_home_cache_prefix_and_configuration_lie_below_the_base(self):
        for name in (
            "HOME",
            "npm_config_cache",
            "npm_config_prefix",
            "npm_config_userconfig",
            "npm_config_globalconfig",
            "GIT_CONFIG_GLOBAL",
        ):
            self.assertIn(self.base, Path(self.env[name]).parents, name)
        self.assertEqual((self.base / "npmrc").read_bytes(), b"")
        self.assertEqual((self.base / "npmrc-global").read_bytes(), b"")

    def test_inherited_npm_settings_and_credentials_are_dropped_and_the_rest_is_kept(self):
        for name in (
            "NPM_CONFIG_REGISTRY",
            "npm_config__auth",
            "NPM_TOKEN",
            "NODE_AUTH_TOKEN",
            "NODE_OPTIONS",
            "XDG_CONFIG_HOME",
        ):
            self.assertNotIn(name, self.env)
        self.assertEqual(self.env["PATH"], "/usr/bin")
        self.assertNotIn("/fictional/person", " ".join(self.env.values()))
        self.assertEqual(INHERITED["HOME"], "/fictional/person")  # the input is not changed
