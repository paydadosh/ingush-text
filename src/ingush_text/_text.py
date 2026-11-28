"""Shared input contract for every text function of the package.

``None`` is treated as an empty string; ``str`` (and subclasses) pass through;
anything else (notably ``bytes``) raises :class:`TypeError` instead of being
silently stringified (``str(b"x")`` would give ``"b'x'"``).
"""
from __future__ import annotations

from typing import Any


def as_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, (bytes, bytearray, memoryview)):
        raise TypeError("expected str or None, got bytes; decode it first (e.g. data.decode('utf-8'))")
    raise TypeError(f"expected str or None, got {type(value).__name__}")
