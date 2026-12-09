"""Redaction of known secret fields in tool output (R7), used by every skill that passes output on."""

import re

TAIL = 2000
SECRET_RE = re.compile(
    r"""(?im)\b([A-Z0-9_-]*(?:TOKEN|SECRET|PASSWORD|PASSWD|API[_-]?KEY|AUTH)[A-Z0-9_-]*)["']?[ \t]*[=:][ \t]*"""
    r"""(?:"(?:[^"\\\n]|\\.)*(?:"|$)|'(?:[^'\\\n]|\\.)*(?:'|$)|[^\r\n]*)"""
)


def redact(text: str) -> str:
    """Known secret fields (NAME containing TOKEN, SECRET, PASSWORD, PASSWD, API_KEY or AUTH, so also Authorization and
    Proxy-Authorization, followed by = or :) lose their value: a quoted value completely (spaces and escaped quotes included; an unclosed
    quote runs to the end of the line), any other value, including an authentication scheme such as `Bearer`, to the end of the line, because
    its end cannot be told. A pattern list, not a detector: secrets in other forms are not recognised, and harmless text after a field
    is redacted too."""
    return SECRET_RE.sub(lambda m: f"{m.group(1)}=<redacted>", text)


def tail(text: str) -> str:
    """The end of an output, redacted before it is cut."""
    return redact(text)[-TAIL:]
