"""Historical 1929-1938 Ingush Latin-to-Cyrillic converter.

Letter-by-letter conversion of the post-1928 Ingush Latin alphabet
(``h = хӀ``, ``ꜧ = хь``, ``y = Ӏ``; Tsokiev 1935 *Abat*, 1934 unified alphabet,
1933 mathematical terminology, Malsagov 1924/1925) into modern Ingush Cyrillic
with canonical palochka ``Ӏ`` (U+04C0).

This converts letters strictly according to the table without rewriting 1930s
spelling conventions (such as ``ей`` vs ``ай`` or historical vowel length).
"""
from __future__ import annotations

import unicodedata
from typing import Any, Iterator

from ._text import as_text
from .palochka import PALOCHKA

_PAL = PALOCHKA  # Ӏ U+04C0

UNITS: list[dict[str, str]] = [
    {"lat": "čh", "cyr": "ч\u04c0", "status": "ok", "src": "Tsokiev 1935; 1934 alphabet"},
    {"lat": "ch", "cyr": "ц\u04c0", "status": "ok", "src": "Tsokiev 1935; 1934 alphabet; 1933 terms"},
    {"lat": "gh", "cyr": "г\u04c0", "status": "ok", "src": "Tsokiev 1935; 1934 alphabet; 1933 terms"},
    {"lat": "kh", "cyr": "к\u04c0", "status": "ok", "src": "Tsokiev 1935; 1934 alphabet; 1933 terms"},
    {"lat": "ph", "cyr": "п\u04c0", "status": "ok", "src": "Tsokiev 1935; 1934 alphabet"},
    {"lat": "qh", "cyr": "къ", "status": "ok", "src": "Tsokiev 1935; 1934 alphabet; 1933 terms"},
    {"lat": "th", "cyr": "т\u04c0", "status": "ok", "src": "Tsokiev 1935; 1934 alphabet; 1933 terms"},
    {"lat": "bh", "cyr": "б\u04c0", "status": "book", "src": "Malsagov 1924; 1931 editions"},
    {"lat": "dh", "cyr": "д\u04c0", "status": "book", "src": "Malsagov 1924; 1931 editions"},
    {"lat": "vh", "cyr": "в\u04c0", "status": "book", "src": "Malsagov 1924; 1931 editions"},
    {"lat": "zh", "cyr": "з\u04c0", "status": "book", "src": "Malsagov 1924; 1931 editions"},
    {"lat": "žh", "cyr": "ж\u04c0", "status": "book", "src": "1931 editions (analogy with zh)"},
    {"lat": "mh", "cyr": "м\u04c0", "status": "uncertain", "src": "1931 editions (analogy with bh/dh)"},
    {"lat": "qqh", "cyr": "ккъ", "status": "book", "src": "1931 editions (analogy with qq)"},
    {"lat": "qq", "cyr": "ккх", "status": "ok", "src": "Uzhakhov 1927; 1933 terms"},
    {"lat": "a", "cyr": "а", "status": "ok", "src": "Tsokiev 1935; 1934 alphabet"},
    {"lat": "ä", "cyr": "аь", "status": "ok", "src": "Tsokiev 1935; 1934 alphabet; 1933 terms"},
    {"lat": "b", "cyr": "б", "status": "ok", "src": "Tsokiev 1935; 1934 alphabet"},
    {"lat": "c", "cyr": "ц", "status": "ok", "src": "Tsokiev 1935; 1934 alphabet"},
    {"lat": "č", "cyr": "ч", "status": "ok", "src": "Tsokiev 1935; 1934 alphabet"},
    {"lat": "d", "cyr": "д", "status": "ok", "src": "Tsokiev 1935; 1934 alphabet"},
    {"lat": "e", "cyr": "е", "status": "ok", "src": "Tsokiev 1935; 1934 alphabet (э initially / post-vocalic)"},
    {"lat": "f", "cyr": "ф", "status": "ok", "src": "Tsokiev 1935; 1934 alphabet"},
    {"lat": "g", "cyr": "г", "status": "ok", "src": "Tsokiev 1935; 1934 alphabet"},
    {"lat": "h", "cyr": "х\u04c0", "status": "ok", "src": "Tsokiev 1935; 1934 alphabet (post-1928)"},
    {"lat": "ꜧ", "cyr": "хь", "status": "ok", "src": "Tsokiev 1935; 1934 alphabet (post-1928)"},
    {"lat": "i", "cyr": "и", "status": "ok", "src": "Tsokiev 1935; 1934 alphabet"},
    {"lat": "j", "cyr": "й", "status": "ok", "src": "Tsokiev 1935; 1934 alphabet"},
    {"lat": "k", "cyr": "к", "status": "ok", "src": "Tsokiev 1935; 1934 alphabet"},
    {"lat": "ļ", "cyr": "л", "status": "uncertain", "src": "1931 editions (OCR/type variant of l)"},
    {"lat": "l", "cyr": "л", "status": "ok", "src": "Tsokiev 1935; 1934 alphabet"},
    {"lat": "m", "cyr": "м", "status": "ok", "src": "Tsokiev 1935; 1934 alphabet"},
    {"lat": "n", "cyr": "н", "status": "ok", "src": "Tsokiev 1935; 1934 alphabet"},
    {"lat": "o", "cyr": "о", "status": "ok", "src": "Tsokiev 1935; 1934 alphabet"},
    {"lat": "ö", "cyr": "оь", "status": "uncertain", "src": "Tsokiev 1935"},
    {"lat": "p", "cyr": "п", "status": "ok", "src": "Tsokiev 1935; 1934 alphabet"},
    {"lat": "q", "cyr": "кх", "status": "ok", "src": "Tsokiev 1935; 1934 alphabet; 1933 terms"},
    {"lat": "r", "cyr": "р", "status": "ok", "src": "Tsokiev 1935; 1934 alphabet"},
    {"lat": "s", "cyr": "с", "status": "ok", "src": "Tsokiev 1935; 1934 alphabet"},
    {"lat": "š", "cyr": "ш", "status": "ok", "src": "Tsokiev 1935; 1934 alphabet"},
    {"lat": "t", "cyr": "т", "status": "ok", "src": "Tsokiev 1935; 1934 alphabet"},
    {"lat": "u", "cyr": "у", "status": "ok", "src": "Tsokiev 1935; 1934 alphabet"},
    {"lat": "ü", "cyr": "уь", "status": "ok", "src": "Tsokiev 1935"},
    {"lat": "v", "cyr": "в", "status": "ok", "src": "Tsokiev 1935; 1934 alphabet"},
    {"lat": "x", "cyr": "х", "status": "ok", "src": "Tsokiev 1935; 1934 alphabet"},
    {"lat": "y", "cyr": _PAL, "status": "ok", "src": "Tsokiev 1935; 1934 alphabet; 1933 terms"},
    {"lat": "z", "cyr": "з", "status": "ok", "src": "Tsokiev 1935; 1934 alphabet"},
    {"lat": "ž", "cyr": "ж", "status": "ok", "src": "Tsokiev 1935; 1934 alphabet"},
]

IOTATED: dict[str, str] = {"a": "я", "ä": "яь", "e": "е", "u": "ю", "ü": "юь"}
AFTER_CONS_SIGN: dict[str, str] = {"g": "ь"}
AFTER_CONS_DEFAULT = "ъ"
VOWELS = frozenset("aeiouäöüáéíóú")
APOS = "'’‘ʼ"
APOS_CYR = "ъ"
LONG: dict[str, str] = {"á": "a", "é": "e", "í": "i", "ó": "o", "ú": "u"}
ACUTE = "\u0301"

_BY_LAT = {u["lat"]: u for u in UNITS}
_MAXLEN = max(len(k) for k in _BY_LAT)


def _is_lat(c: str) -> bool:
    if not c or not c.isalpha():
        return False
    return unicodedata.name(c, "").startswith("LATIN")


def _is_cyr(c: str) -> bool:
    return bool(c) and unicodedata.name(c, "").startswith("CYRILLIC")


def _vowel_e(base: str, prev: str, opts: dict[str, Any]) -> str:
    if opts.get("e_always_ye"):
        return "е"
    return "э" if (prev in ("", "'") or prev in VOWELS) else "е"


def _single(v: str, units: dict[str, dict[str, str]]) -> str:
    return units[v]["cyr"] if v in units else v


def _cnt(counts: Any, key: str) -> None:
    if counts is not None:
        counts[key] += 1


def convert_word(
    word: str,
    units: dict[str, dict[str, str]] | None = None,
    opts: dict[str, Any] | None = None,
    counts: Any = None,
) -> str:
    """Convert a single 1930s Ingush Latin word to Cyrillic, preserving case."""
    word = as_text(word)
    if not word:
        return ""
    if units is None:
        units = _BY_LAT
        maxlen = _MAXLEN
    else:
        maxlen = max((len(k) for k in units), default=0)
    opts = opts or {}
    w = unicodedata.normalize("NFC", word)
    letters = [c for c in w if c.isalpha()]
    all_caps = len(letters) > 1 and all(c.isupper() for c in letters)
    # Build aligned lowercase/original/case arrays so case-expanding chars (e.g. 'İ') never fail.
    low_chars: list[str] = []
    up_flags: list[bool] = []
    orig_chars: list[str] = []
    for ch in w:
        lo = ch.lower()
        up = ch.isupper()
        for idx, lc in enumerate(lo):
            low_chars.append(lc)
            up_flags.append(up if idx == 0 else False)
            orig_chars.append(ch if len(lo) == 1 else lc)
    low = "".join(low_chars)
    out: list[tuple[str, bool]] = []
    i, n = 0, len(low)
    prev = ""
    prev_unit = ""
    while i < n:
        c = low[i]
        up = up_flags[i]
        if c in APOS:
            if prev and (prev in VOWELS or i + 1 < n):
                out.append((opts.get("apos", APOS_CYR), False))
                _cnt(counts, "’→ъ")
            else:
                out.append((orig_chars[i], False))
                _cnt(counts, "’ (elision)")
            prev, prev_unit = "'", "'"
            i += 1
            continue
        if c == "j" and i + 1 < n and (low[i + 1] in IOTATED or LONG.get(low[i + 1], "") in IOTATED):
            raw_v = low[i + 1]
            is_long = raw_v in LONG
            v = LONG[raw_v] if is_long else raw_v
            at_start = prev in ("", "'") or prev in VOWELS
            if at_start or opts.get("j_plain"):
                cyr = IOTATED[v] if not opts.get("j_plain") else "й" + _single(v, units)
            else:
                sign = AFTER_CONS_SIGN.get(prev_unit, opts.get("cons_sign", AFTER_CONS_DEFAULT))
                cyr = sign + IOTATED[v]
            if is_long:
                cyr += ACUTE
            out.append((cyr, up))
            _cnt(counts, "j" + raw_v)
            prev, prev_unit = raw_v, "j" + raw_v
            i += 2
            continue
        if c in LONG:
            base = LONG[c]
            cyr = _vowel_e(base, prev, opts) if base == "e" else _single(base, units)
            out.append((cyr + ACUTE, up))
            _cnt(counts, c)
            prev, prev_unit = c, c
            i += 1
            continue
        if c == "e":
            out.append((_vowel_e("e", prev, opts), up))
            _cnt(counts, "e")
            prev, prev_unit = "e", "e"
            i += 1
            continue
        for length in range(min(maxlen, n - i), 0, -1):
            seg = low[i : i + length]
            if seg in units:
                out.append((units[seg]["cyr"], up))
                _cnt(counts, seg)
                prev, prev_unit = seg[-1], seg
                i += length
                break
        else:
            out.append((orig_chars[i], False))
            _cnt(counts, "?" + c)
            prev, prev_unit = c, c
            i += 1
    res: list[str] = []
    for cyr, up in out:
        if all_caps:
            res.append(cyr.upper())
        elif up and cyr:
            res.append(cyr[0].upper() + cyr[1:])
        else:
            res.append(cyr)
    return "".join(res)


_QUOTE_PAIRS = frozenset({("'", "'"), ("\u2018", "\u2019")})


def iter_tokens(text: str) -> Iterator[tuple[int, int, bool]]:
    """Yield ``(start, end, is_latin_word)`` spans across ``text``."""
    text = as_text(text)
    if not text:
        return
    i, n = 0, len(text)
    while i < n:
        if _is_lat(text[i]):
            j = i
            while j < n:
                if _is_lat(text[j]):
                    j += 1
                elif text[j] in APOS and j + 1 <= n:
                    nxt = text[j + 1] if j + 1 < n else ""
                    if _is_lat(nxt):
                        j += 1
                    elif not nxt.isalpha() and not (i > 0 and (text[i - 1], text[j]) in _QUOTE_PAIRS):
                        j += 1
                        break
                    else:
                        break
                elif unicodedata.combining(text[j]):
                    j += 1
                else:
                    break
            if (i > 0 and _is_cyr(text[i - 1])) or (j < n and _is_cyr(text[j])):
                yield i, j, False
            else:
                yield i, j, True
            i = j
        else:
            j = i
            while j < n and not _is_lat(text[j]):
                j += 1
            yield i, j, False
            i = j


def latin1930_to_cyrillic(
    text: str,
    *,
    units: dict[str, dict[str, str]] | None = None,
    opts: dict[str, Any] | None = None,
    counts: Any = None,
    pairs: list[tuple[str, str]] | None = None,
) -> str:
    """Convert 1929-1938 Ingush Latin text to modern Ingush Cyrillic.

    Cyrillic, digits, and punctuation pass through unchanged; case is preserved.

    >>> latin1930_to_cyrillic("Ꜧaža-Murd")
    'Хьажа-Мурд'
    >>> latin1930_to_cyrillic("čhoagha")
    'чӀоагӀа'
    """
    text = as_text(text)
    parts: list[str] = []
    for s, e, lat in iter_tokens(text or ""):
        chunk = text[s:e]
        if lat:
            cyr = convert_word(chunk, units, opts, counts)
            if pairs is not None:
                pairs.append((chunk, cyr))
            parts.append(cyr)
        else:
            parts.append(chunk)
    return "".join(parts)


__all__ = [
    "UNITS",
    "convert_word",
    "iter_tokens",
    "latin1930_to_cyrillic",
]
