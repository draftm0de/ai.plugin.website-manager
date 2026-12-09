"""Isolated profile for tests that start real external tools (testing standard: native tests use isolated homes).

Own HOME, npm cache, npm user and global configuration and npm prefix below one temporary folder. Inherited npm settings
and registry credentials are dropped, so that a run never reads or changes the personal installation."""

from pathlib import Path

DROPPED_PREFIXES = ("npm_config_", "npm_package_", "xdg_")
DROPPED_NAMES = ("npm_token", "node_auth_token", "node_options")


def isolated_environment(base, inherited):
    """A copy of `inherited` (a mapping of environment variables) that uses only folders below `base`."""
    base = Path(base)
    env = {
        k: v
        for k, v in inherited.items()
        if not k.lower().startswith(DROPPED_PREFIXES) and k.lower() not in DROPPED_NAMES
    }
    home, cache, prefix = base / "home", base / "npm-cache", base / "npm-prefix"
    for folder in (home, cache, prefix):
        folder.mkdir(parents=True, exist_ok=True)
    user_config, global_config = base / "npmrc", base / "npmrc-global"
    for config in (user_config, global_config):
        config.touch()
    env.update(
        HOME=str(home),
        npm_config_cache=str(cache),
        npm_config_prefix=str(prefix),
        npm_config_userconfig=str(user_config),
        npm_config_globalconfig=str(global_config),
        npm_config_update_notifier="false",
        ASTRO_TELEMETRY_DISABLED="1",
        GIT_CONFIG_GLOBAL=str(base / "gitconfig"),
        GIT_CONFIG_NOSYSTEM="1",
    )
    return env
