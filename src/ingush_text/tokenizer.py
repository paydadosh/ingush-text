"""Palochka- and diacritic-safe tokenization for Ingush text.

Standard regex classes like ``[А-Яа-яЁё]+`` omit the Cyrillic palochka ``Ӏ``
(U+04C0) and ``ӏ`` (U+04CF) as well as combining vowel-length acutes (``да́ха``),
causing words like ``ЦӀи`` or ``да́ха`` to split into broken fragments.
"""
from __future__ import annotations

import re
import unicodedata

from ._text import as_text
from .normalize import normalize_for_index, strip_stress

#: Combining mark block kept inside word tokens (vowel-length acute, macron, etc.).
WORD_MARKS = "\u0300-\u036f"

# Full Cyrillic block (U+0400-U+04FF) keeps both Ӏ (U+04C0) and ӏ (U+04CF) inside
# words; digits, ASCII Latin, Latin-Extended (e.g. á), '|', and combining marks
# stay attached so lookalike palochkas and vowel-length marks never split a word.
_QUERY_TOKEN_RE = re.compile(
    rf"[0-9A-Za-z\u00c0-\u00d6\u00d8-\u00f6\u00f8-\u024f\u0400-\u04ff|{WORD_MARKS}]+"
)

# Internal: for already-normalized lowercase index strings (palochka = ӏ U+04CF).
# Deliberately NOT public: the class has no uppercase Ӏ (U+04C0), so raw text
# such as 'ЦӀи' would be split into 'Ц' + 'и'. Use tokenize() for raw text.
_FTS_TOKEN_RE = re.compile(r"[0-9A-Za-zА-Яа-яЁё\u04cf]+")


def _is_mark(ch: str) -> bool:
    return "\u0300" <= ch <= "\u036f"


def tokenize(text: str, *, keep_marks: bool = False) -> list[str]:
    """Split raw Ingush/Russian/mixed text into word tokens without breaking on ``Ӏ``.

    Keeps uppercase/lowercase palochka (``Ӏ``/``ӏ``), lookalike palochkas
    (``I``, ``l``, ``1``, ``|``), and combining diacritics attached to their word.
    By default strips stress/length marks (preserving ``й`` and ``ё``); set
    ``keep_marks=True`` to retain vowel-length acutes (e.g. ``"да́ха"``).

    >>> tokenize("ЦӀи а гӀалгӀай мотт")
    ['ЦӀи', 'а', 'гӀалгӀай', 'мотт']
    >>> tokenize("да́ха", keep_marks=True)
    ['да́ха']
    >>> tokenize("да́ха")
    ['даха']
    """
    text = as_text(text)
    toks = _QUERY_TOKEN_RE.findall(text or "")
    if not keep_marks:
        toks = [strip_stress(t) for t in toks]
    # Standalone combining marks or bare pipe separators ('||') are not words.
    return [t for t in toks if any(ch != "|" and not _is_mark(ch) for ch in t)]


def _fts_tokens(normalized_text: str) -> list[str]:
    """Internal: FTS tokens of text already passed through ``normalize_for_index``.

    Not part of the public API (see ``_FTS_TOKEN_RE``).
    """
    return _FTS_TOKEN_RE.findall(normalized_text or "")


def length_marks(word: str) -> frozenset[int]:
    """Return 0-based letter positions carrying a vowel-length acute (U+0301).

    In Ingush lexicography, an acute accent marks vowel length rather than Russian
    stress and distinguishes homographs (e.g. ``да́ха`` vs ``даха``). ``й`` and ``ё``
    count as single base letters; dictionary markers ``||`` are ignored.

    >>> length_marks("да́ха")
    frozenset({1})
    >>> length_marks("даха")
    frozenset()
    """
    word = as_text(word)
    pos: set[int] = set()
    n = 0
    for ch in unicodedata.normalize("NFD", (word or "").replace("||", "")):
        if ch == "\u0301":
            if n:
                pos.add(n - 1)
        elif not unicodedata.combining(ch):
            n += 1
    return frozenset(pos)


def length_signature(text: str) -> tuple[str, tuple[frozenset[int], ...]]:
    """Return ``(normalized_bare_key, per_token_acute_positions)`` for homograph matching."""
    toks = tokenize(text, keep_marks=True)
    return (
        " ".join(normalize_for_index(t) for t in toks),
        tuple(length_marks(t) for t in toks),
    )


__all__ = [
    "WORD_MARKS",
    "tokenize",
    "length_marks",
    "length_signature",
]
