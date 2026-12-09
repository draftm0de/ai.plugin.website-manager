"""Deterministic input checks. No decisions are left to the caller."""

import json
import re
from pathlib import Path

from errors import Ask
from messages_base import Failure

DOMAIN_RE = re.compile(r"^(?=.{4,253}$)([a-z0-9]([a-z0-9-]*[a-z0-9])?\.)+[a-z]{2,}$")


def load_config(skill_root: Path) -> dict:
    return json.loads((skill_root / "types.json").read_text(encoding="utf-8"))


def supported_types(config: dict) -> list:
    return sorted(config["types"])


SITE_ID_RE = re.compile(r"^[a-z0-9]([a-z0-9.-]*[a-z0-9])?$")


def check_site_id(site):
    """The stable internal site ID (manifest `name`, folder name, ownership key). Not a domain and never a public address."""
    if not site:
        raise Ask("ASK_SITE_ID")  # caught here
    if not SITE_ID_RE.match(site):
        raise Failure("SITE_ID_INVALID", value=site)
    return site


def check_domain(domain):
    if not domain:
        raise Ask("ASK_DOMAIN")  # caught here
    if not DOMAIN_RE.match(domain):
        raise Failure("DOMAIN_INVALID", value=domain)
    return domain


def check_type(site_type, config: dict):
    types = supported_types(config)
    if not site_type:
        raise Ask("ASK_TYPE", types=", ".join(types))  # caught here
    if site_type not in config["types"]:
        raise Failure("TYPE_UNSUPPORTED", value=site_type, types=", ".join(types))
    return site_type


def check_port(value):
    if value is not None and not 1024 <= value <= 65535:
        raise Failure("PORT_RANGE", value=value)
    return value
