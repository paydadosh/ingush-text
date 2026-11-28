"""Ingush Cyrillic-to-Latin transliteration (1934 historical and Nichols ASCII schemes).

Same tables and rules as the PaydaDosh /latin page (https://paydadosh.ru/latin);
the bundled test fixture (``tests/fixtures/ingush_latin_cases.json``) is shared
with the site. Explicit Unicode code-point ranges are used so that ports to other
languages can reproduce the behaviour.
"""
from __future__ import annotations

import copy
import json
import unicodedata
from functools import lru_cache
from importlib import resources
from typing import Any, Iterator

from ._text import as_text
from .palochka import PALOCHKA, PALOCHKA_LOWER

SCHEMES: tuple[str, ...] = ("1934", "ascii")
DEFAULT_SCHEME = "1934"
_PAL = PALOCHKA_LOWER          # ӏ U+04CF — palochka letter unit in the tables
_PAL_DISPLAY = PALOCHKA        # Ӏ U+04C0 — palochka in cleaned text
_KEEP_COMPOSED = frozenset("йЙёЁ")


@lru_cache(maxsize=1)
def _load_data() -> dict[str, Any]:
    raw = (
        resources.files("ingush_text")
        .joinpath("data")
        .joinpath("ingush_latin.json")
        .read_text(encoding="utf-8")
    )
    return json.loads(raw)


def data() -> dict[str, Any]:
    """Return a fresh copy of the bundled transliteration table JSON."""
    return copy.deepcopy(_load_data())


MAX_TEXT: int = int(_load_data()["max_text"])
RULES: str = str(_load_data()["rules"])


def _is_cyr(c: str) -> bool:
    return bool(c) and "\u0400" <= c <= "\u052f"


def _is_ascii_letter(c: str) -> bool:
    return bool(c) and ("A" <= c <= "Z" or "a" <= c <= "z")


def _is_latin_ext(c: str) -> bool:
    return bool(c) and "\u00c0" <= c <= "\u024f" and c not in "\u00d7\u00f7"


def _is_digit(c: str) -> bool:
    return bool(c) and "0" <= c <= "9"


def _is_mark(c: str) -> bool:
    return bool(c) and "\u0300" <= c <= "\u036f"


def _is_word_char(c: str) -> bool:
    return _is_ascii_letter(c) or _is_latin_ext(c) or _is_cyr(c) or _is_mark(c)


def _low(c: str) -> str:
    return _PAL if c in (_PAL_DISPLAY, _PAL) else c.lower()


def _is_upper(c: str) -> bool:
    return c not in (_PAL_DISPLAY, _PAL) and c.lower() != c


def _is_cased(c: str) -> bool:
    return c not in (_PAL_DISPLAY, _PAL) and c.lower() != c.upper()


class _Rules:
    def __init__(self, d: dict[str, Any]):
        self.units = frozenset(d["alphabet"])
        self.digraphs = frozenset(u for u in d["alphabet"] if len(u) == 2)
        self.vowels = frozenset(d["vowels"])
        self.iot_after = frozenset(d["iotation_after"])
        self.split = {(a, b) for a, b in d["split"]}
        self.pal_letters = d["palochka"]["letters"]
        self.pal_pipe = d["palochka"]["pipe"]
        self.pal_digit = d["palochka"]["digit"]
        self.pipe_after = d["palochka"]["pipe_after"]
        self.pipe_before = d["palochka"]["pipe_before"]
        self.homoglyphs = dict(d["homoglyphs"])
        self.length_marks = frozenset(d["length_marks"])
        self.silent = {(a, b) for a, nxt in d["silent_before"].items() for b in nxt}
        self.sentence_end = d["sentence"]["end"]
        self.sentence_neutral = d["sentence"]["neutral"]
        self.schemes: dict[str, tuple[dict[str, tuple[str, str | None]], str, bool, str]] = {}
        for key, sch in d["schemes"].items():
            letters = {u: (v["lat"], v.get("iot")) for u, v in sch["letters"].items()}
            missing = self.units - set(letters)
            if missing:
                raise ValueError(f"scheme {key}: missing letters {sorted(missing)}")
            self.schemes[key] = (
                letters,
                sch.get("length_mark") or "",
                bool(sch.get("length_double")),
                sch.get("hiatus") or "",
            )


@lru_cache(maxsize=1)
def _rules() -> _Rules:
    return _Rules(_load_data())


def fold_homoglyphs(text: str) -> str:
    """Fold Latin lookalike letters inside Cyrillic words before transliteration."""
    text = as_text(text)
    if not text:
        return ""
    R = _rules()
    out: list[str] = []
    i, n = 0, len(text)
    while i < n:
        if not _is_word_char(text[i]):
            out.append(text[i])
            i += 1
            continue
        j = i
        while j < n and _is_word_char(text[j]):
            j += 1
        word = text[i:j]
        has_cyr = any(_is_cyr(c) for c in word)
        foreign = [c for c in word if (_is_ascii_letter(c) or _is_latin_ext(c))]
        if has_cyr and foreign and all(c in R.homoglyphs or c in R.pal_letters for c in foreign):
            word = "".join(R.homoglyphs.get(c, c) for c in word)
        out.append(word)
        i = j
    return "".join(out)


def _pipe_ok(prev: str, nxt: str, R: _Rules) -> bool:
    if prev == "|" or nxt == "|" or prev in (_PAL_DISPLAY, _PAL) or nxt in (_PAL_DISPLAY, _PAL):
        return False
    if _is_cyr(nxt) and _is_upper(nxt) and not (_is_cyr(prev) and _is_upper(prev)):
        return False
    if _is_cyr(prev) and _is_cyr(nxt):
        return True
    if _is_cyr(prev):
        return nxt == "" or nxt in R.pipe_after
    return prev == "" or prev in R.pipe_before


def fold_palochka(text: str) -> str:
    """Fold palochka lookalikes (including ``|`` with verse-break guards and ``L``) -> ``Ӏ``."""
    text = as_text(text)
    if not text:
        return ""
    R = _rules()
    s = text
    out: list[str] = []
    for i, c in enumerate(s):
        if c in R.pal_letters or c == R.pal_pipe:
            prev = out[-1] if out else ""
            nxt = s[i + 1] if i + 1 < len(s) else ""
            ok = _is_cyr(prev) or (_is_cyr(nxt) and not _is_ascii_letter(prev))
            if ok and c == R.pal_pipe:
                ok = _pipe_ok(prev, nxt, R)
            if ok:
                c = _PAL_DISPLAY
        out.append(c)
    s = "".join(out)
    out = []
    for i, c in enumerate(s):
        if c == R.pal_digit:
            prev = out[-1] if out else ""
            nxt = s[i + 1] if i + 1 < len(s) else ""
            if (_is_cyr(prev) and not _is_digit(nxt)) or (_is_cyr(nxt) and not _is_digit(prev)):
                c = _PAL_DISPLAY
        out.append(c)
    return "".join(out)


def clean_for_translit(text: str) -> str:
    """NFC + homoglyph folding + palochka folding prior to transliteration."""
    text = as_text(text)
    return fold_palochka(fold_homoglyphs(unicodedata.normalize("NFC", text or "")))


def _explode(s: str) -> list[str]:
    out: list[str] = []
    for c in s:
        if _is_cyr(c) and c not in _KEEP_COMPOSED:
            d = unicodedata.normalize("NFD", c)
            if len(d) > 1:
                out.extend(d)
                continue
        out.append(c)
    return out


def tokenize_letters(text: str) -> list[list[Any]]:
    """Split cleaned text into ``[[letter_unit | None, original, is_long], ...]``."""
    text = as_text(text)
    if not text:
        return []
    R = _rules()
    s = _explode(text)
    n = len(s)
    toks: list[list[Any]] = []

    def attach(tok: list[Any], mark: str) -> None:
        if mark in R.length_marks and tok[0] in R.vowels:
            tok[2] = True

    i = 0
    while i < n:
        c = s[i]
        lo = _low(c)
        if lo not in R.units:
            if _is_mark(c) and toks and toks[-1][0] is not None:
                attach(toks[-1], c)
            else:
                toks.append([None, c, False])
            i += 1
            continue
        j = i + 1
        marks: list[str] = []
        while j < n and _is_mark(s[j]):
            marks.append(s[j])
            j += 1
        if j < n:
            two = lo + _low(s[j])
            after = _low(s[j + 1]) if j + 1 < n else ""
            if two in R.digraphs and (two, after) not in R.split:
                tok = [two, c + s[j], False]
                for m in marks:
                    attach(tok, m)
                toks.append(tok)
                i = j + 1
                continue
        tok = [lo, c, False]
        for m in marks:
            attach(tok, m)
        toks.append(tok)
        i = j
    return toks


def _title(v: str) -> str:
    for k, c in enumerate(v):
        if c.lower() != c.upper():
            return v[:k] + c.upper() + v[k + 1 :]
    return v


def _first_cased(orig: str) -> str:
    return next((c for c in orig if _is_cased(c)), "")


def _all_caps(toks: list[list[Any]]) -> bool:
    cased = [(k, f) for k, f in ((k, _first_cased(t[1])) for k, t in enumerate(toks)) if f]
    return bool(cased) and all(_is_upper(f) for _, f in cased) and (len(cased) >= 2 or cased[0][0] > 0)


def _word(
    toks: list[list[Any]],
    sch: tuple[dict[str, tuple[str, str | None]], str, bool, str],
    R: _Rules,
    start: bool,
) -> str:
    letters, length_mark, length_double, hiatus = sch
    all_caps = _all_caps(toks)
    out: list[str] = []
    prev: str | None = None
    for k, (unit, orig, is_long) in enumerate(toks):
        lat, iot = letters[unit]
        if iot and (prev is None or prev in R.vowels or prev in R.iot_after):
            lat = iot
        if k + 1 < len(toks) and (unit, toks[k + 1][0]) in R.silent:
            lat = ""
        if is_long and length_mark:
            lat += length_mark
        elif is_long and length_double and lat:
            lat += lat[-1]
        if (
            hiatus
            and lat
            and prev in R.vowels
            and unit in R.vowels
            and out
            and out[-1]
            and out[-1][-1].lower() == lat[0].lower()
        ):
            lat = hiatus + lat
        if all_caps:
            lat = lat.upper()
        elif k == 0 and unit == _PAL and start:
            lat = _title(lat)
        else:
            first = _first_cased(orig)
            if first and _is_upper(first):
                lat = _title(lat)
        out.append(lat)
        prev = unit
    return "".join(out)


def _words(toks: list[list[Any]], R: _Rules) -> Iterator[tuple[int, int, bool]]:
    k, n, start = 0, len(toks), True
    while k < n:
        if toks[k][0] is None:
            c = toks[k][1]
            if c in R.sentence_end:
                start = True
            elif c not in R.sentence_neutral:
                start = False
            k += 1
            continue
        m = k
        while m < n and toks[m][0] is not None:
            m += 1
        yield k, m, start
        start = False
        k = m


def _render(toks: list[list[Any]], scheme: str, R: _Rules) -> str:
    if scheme not in R.schemes:
        raise ValueError(f"unknown scheme {scheme!r}; expected one of {', '.join(R.schemes)}")
    sch = R.schemes[scheme]
    out: list[str] = []
    k = 0
    for a, b, start in _words(toks, R):
        out.extend(t[1] for t in toks[k:a])
        out.append(_word(toks[a:b], sch, R, start))
        k = b
    out.extend(t[1] for t in toks[k:])
    return unicodedata.normalize("NFC", "".join(out))


def transliterate(text: str, scheme: str = DEFAULT_SCHEME) -> str:
    """Transliterate Ingush Cyrillic to Latin using ``scheme`` (``'1934'`` or ``'ascii'``).

    >>> transliterate("ГӀалгӀай мотт")
    'Ghalghaj mott'
    >>> transliterate("Аьттув хилба шун!", "ascii")
    'Eattuv xilba shun!'
    """
    return _render(tokenize_letters(clean_for_translit(text)), scheme, _rules())


def transliterate_all(text: str) -> dict[str, str]:
    """Transliterate Ingush Cyrillic into every supported scheme (``1934`` and ``ascii``)."""
    toks = tokenize_letters(clean_for_translit(text))
    R = _rules()
    return {key: _render(toks, key, R) for key in SCHEMES}


def palochka_unsure(text: str, limit: int | None = 20) -> list[str]:
    """List words starting with ``Ӏ`` outside sentence-initial position (ambiguous capitalization).

    At most ``limit`` distinct words, in order of first occurrence; ``limit=None``
    lists all of them.
    """
    text = as_text(text)
    if (limit is not None and limit <= 0) or not text:
        return []
    R = _rules()
    toks = tokenize_letters(clean_for_translit(text))
    seen: dict[str, None] = {}
    for a, b, start in _words(toks, R):
        w = toks[a:b]
        if not start and w[0][0] == _PAL and not _all_caps(w):
            word = "".join(t[1] for t in w)
            if word not in seen:
                seen[word] = None
                if limit is not None and len(seen) >= limit:
                    break
    return list(seen)


__all__ = [
    "SCHEMES",
    "DEFAULT_SCHEME",
    "RULES",
    "data",
    "clean_for_translit",
    "tokenize_letters",
    "transliterate",
    "transliterate_all",
    "palochka_unsure",
]
