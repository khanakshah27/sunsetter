"""Stable fingerprints for failure messages."""

import hashlib
import re

_PATTERNS = [
    (re.compile(r"\b\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:?\d{2})?"), "<time>"),
    (re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.I), "<uuid>"),
    (re.compile(r"\b0x[0-9a-f]+\b", re.I), "<addr>"),
    (re.compile(r"(/private)?/(tmp|var/folders)/\S+"), "<tmp>"),
    (re.compile(r"\d+(\.\d+)?"), "<n>"),
]


def normalize(message: str) -> str:
    """Strip the parts of a message that change between identical failures."""
    for pattern, placeholder in _PATTERNS:
        message = pattern.sub(placeholder, message)
    return " ".join(message.split())[:500]


def fingerprint(message: str) -> str:
    return hashlib.sha256(normalize(message).encode()).hexdigest()[:12]
