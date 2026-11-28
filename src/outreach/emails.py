"""Turn an email address heard on a call into a written one, and check it looks valid."""

from __future__ import annotations

import re

_SPOKEN = [
    (r"\bat the rate( of)?\b", "@"),
    (r"\bat\b", "@"),
    (r"\bdot\b", "."),
    (r"\bunderscore\b", "_"),
    (r"\b(hyphen|dash)\b", "-"),
]
_VALID = re.compile(r"^[a-z0-9._%+-]+@[a-z0-9-]+(\.[a-z0-9-]+)+$")


def normalize_email(heard: str) -> str:
    """'priya dot s at the rate antino dot com' -> 'priya.s@antino.com'."""
    text = heard.strip().lower()
    if "@" not in text:
        for pattern, repl in _SPOKEN:
            text = re.sub(pattern, repl, text)
    return re.sub(r"\s+", "", text).strip(".")


def is_valid_email(address: str) -> bool:
    return bool(_VALID.match(address))
