"""Vigesimal Ingush numerals up to 10^21 - 1 (cardinal, ordinal, and class forms).

Python implementation of the rules of the PaydaDosh numerals page
(https://paydadosh.ru/numbers):
- Base-20 (vigesimal) counting: ``20 = ткъо``, ``40 = шовзткъа`` (2×20),
  ``60 = кховзткъа`` (3×20), ``80 = дезткъа`` (4×20).
- Hundreds: ``бӀаь``; scales: ``эзар``, ``эзарза эзар`` (10^6), ``миркха`` (10^9),
  ``триллион``, ``квадриллион``, ``квинтиллион`` (up to ``10^21 - 1``).
- Grammatical classes: words built from ``диъ`` (4), ``дийтта`` (14), ``дезткъа`` (80)
  take a class prefix agreeing with the noun; ``cardinal()`` and ``ordinal()`` return
  the citation ``д``-class form and :func:`class_variable` lists which words vary by
  class. Collective/distributive class forms for 4 and 14 follow Ausheva's reference
  table.

By default outputs use the display palochka ``Ӏ`` (U+04C0). The PaydaDosh site
code and the /numbers page write ``ӏ`` (U+04CF): pass ``palochka="ӏ"`` to get the
same strings.
"""
from __future__ import annotations

import re
from typing import Any

from .palochka import PALOCHKA, PALOCHKA_LOWER

_UNITS = ["", "ца\u04cf", "шиъ", "кхоъ", "диъ", "пхиъ", "ялх", "ворх\u04cf", "барх\u04cf", "ийс"]
_ATTR = ["", "цхьа", "ши", "кхо", "диъ", "пхи", "ялх", "ворх\u04cf", "барх\u04cf", "ийс"]
_TEENS = {
    10: "итт", 11: "цхьайтта", 12: "шийтта", 13: "кхойтта", 14: "дийтта",
    15: "пхийтта", 16: "ялхайтта", 17: "вурийтта", 18: "барайтта", 19: "ткъеста",
}
_TENS = {
    20: ("ткъо", "ткъаь"),
    40: ("шовзткъа", "шовзткъе"),
    60: ("кховзткъа", "кховзткъе"),
    80: ("дезткъа", "дезткъе"),
}
_SCALE = ["", "эзар", "эзарза эзар", "миркха", "триллион", "квадриллион", "квинтиллион"]
_ORD = {
    "ца\u04cf": "цхьоалаг\u04cfа",
    "шиъ": "шоллаг\u04cfа",
    "кхоъ": "кхоалаг\u04cfа",
    "диъ": "диълаг\u04cfа",
    "пхиъ": "пхелаг\u04cfа",
    "ялх": "ялхлаг\u04cfа",
    "ворх\u04cf": "ворх\u04cfлаг\u04cfа",
    "барх\u04cf": "барх\u04cfлаг\u04cfа",
    "ийс": "ийслаг\u04cfа",
    "итт": "иттлаг\u04cfа",
    "ткъо": "ткъоалаг\u04cfа",
    "шовзткъа": "шовзткълаг\u04cfа",
    "кховзткъа": "кховзткълаг\u04cfа",
    "дезткъа": "дезткълаг\u04cfа",
    "ткъеста": "ткъесталаг\u04cfа",
    "б\u04cfаь": "б\u04cfоалаг\u04cfа",
    "эзар": "эзарлаг\u04cfа",
}
MAX_NUMBER = 1000 ** len(_SCALE) - 1

_COLLECTIVE: dict[int, str] = {
    2: "шаккхе", 3: "кхоккхе", 4: "диъэ", 5: "пхиъэ",
    7: "ворхх\u04cfе", 8: "бархх\u04cfе", 9: "ийссе",
}
CLASS_LETTERS: tuple[str, ...] = ("в", "й", "б", "д")
_CLASS_FORMS: dict[int, dict[str, dict[str, str]]] = {
    4: {
        "collective": {"в": "виъэ", "й": "йиъэ", "б": "биъэ", "д": "диъэ"},
        "distributive": {"в": "виъ-виъ", "й": "йиъ-йиъ", "б": "биъ-биъ", "д": "диъ-диъ"},
    },
    14: {
        "collective": {"в": "вийтте", "й": "йийтте", "б": "бийтте", "д": "дийтте"},
    },
}

_CLASS_WORD = re.compile(r"^(?:диъ|дийтт|дезткъ)")
# Same text as PaydaDosh numbers_inh.CLASS_NOTE_*: the note is fed to LLM prompts
# (assistant, MCP), hence the explicit "do not substitute the letter yourself" guard.
CLASS_NOTE_VARIABLE = (
    "Слова от «диъ» (4) и производных (дийтта 14, дезткъа 80) и составные с ними начинаются с классного "
    "показателя и меняются по классу существительного (справка страницы /numbers; в корпусе — «вийтта саг»). "
    "Здесь они в форме класса д: {words}. Форм классов в, й, б для них здесь нет — не подставляй букву сам, "
    "проверь по словарю или корпусу.")
CLASS_NOTE_FIXED = (
    "В этом числе нет слов от «диъ» (4), «дийтта» (14), «дезткъа» (80) — по справке страницы /numbers только "
    "они меняются по классам; остальное от класса не зависит.")


def _apply_palochka(text: str, palochka: str) -> str:
    if palochka == PALOCHKA_LOWER:
        return text
    return text.replace(PALOCHKA_LOWER, palochka)


def _s19(n: int, a: bool) -> str:
    return (_ATTR if a else _UNITS)[n] if n < 10 else _TEENS[n]


def _s99(n: int, a: bool) -> str:
    if not n:
        return ""
    if n < 20:
        return _s19(n, a)
    b = (n // 20) * 20
    r = n - b
    return f"{_TENS[b][1]} {_s19(r, a)}" if r else _TENS[b][0]


def _s999(n: int, a: bool) -> str:
    h, r = n // 100, n % 100
    parts: list[str] = []
    if h:
        parts.append(f"{_ATTR[h]} б\u04cfаь")
    if r:
        parts.append(_s99(r, a))
    return " ".join(parts)


def cardinal(n: int, *, palochka: str = PALOCHKA) -> str | None:
    """Convert a non-negative integer up to ``10^21 - 1`` to an Ingush cardinal numeral.

    ``0`` returns the PaydaDosh site string for zero, kept for compatibility
    only: it is not confirmed by a printed source.

    >>> cardinal(44)
    'шовзткъе диъ'
    """
    if isinstance(n, bool) or not isinstance(n, int) or n < 0:
        return None
    if n == 0:
        return _apply_palochka("ц\u04cfаккъал", palochka)
    groups: list[int] = []
    cur = n
    while cur > 0:
        groups.append(cur % 1000)
        cur //= 1000
    if len(groups) > len(_SCALE):
        return None
    parts: list[str] = []
    for i in range(len(groups) - 1, -1, -1):
        if not groups[i]:
            continue
        parts.append(f"{_s999(groups[i], True)} {_SCALE[i]}" if i > 0 else _s999(groups[i], False))
    raw = re.sub(r"\s+", " ", " ".join(parts)).strip()
    return _apply_palochka(raw, palochka)


def _ord_word(w: str) -> str:
    if w in _ORD:
        return _ORD[w]
    return w[:-1] + "лаг\u04cfа" if w.endswith("тта") else w + "лаг\u04cfа"


def ordinal(n: int, *, palochka: str = PALOCHKA) -> str | None:
    """Convert a positive integer up to ``10^21 - 1`` to an Ingush ordinal numeral.

    Returns ``None`` for ``0``, negative numbers, or values exceeding ``MAX_NUMBER``.

    >>> ordinal(2)
    'шоллагӀа'
    >>> ordinal(44)
    'шовзткъе диълагӀа'
    """
    if isinstance(n, bool) or not isinstance(n, int) or n <= 0:
        return None
    card = cardinal(n, palochka=PALOCHKA_LOWER)
    if not card:
        return None
    words = card.split(" ")
    words[-1] = _ord_word(words[-1])
    return _apply_palochka(" ".join(words), palochka)


def class_forms(n: int, cls: str = "") -> dict[str, str] | dict[str, dict[str, str]]:
    """Return attested collective/distributive class forms for 4 and 14.

    Any other ``n``, and anything that is not an ``int`` (``4.0``, ``"4"``,
    ``True``, ``[4]``), gives ``{}``, as :func:`cardinal` gives ``None``.
    """
    if isinstance(n, bool) or not isinstance(n, int):
        return {}
    forms = _CLASS_FORMS.get(n) or {}
    if cls in CLASS_LETTERS:
        return {kind: row[cls] for kind, row in forms.items() if cls in row}
    return {kind: dict(row) for kind, row in forms.items()}


def class_variable(n: int, *, palochka: str = PALOCHKA) -> list[str]:
    """List words in the cardinal/ordinal of ``n`` derived from ``диъ`` (4) that inflect by class."""
    words: list[str] = []
    for text in (cardinal(n, palochka=PALOCHKA_LOWER) or "", ordinal(n, palochka=PALOCHKA_LOWER) or ""):
        for w in text.split():
            if _CLASS_WORD.match(w):
                disp = _apply_palochka(w, palochka)
                if disp not in words:
                    words.append(disp)
    return words


def class_note(n: int, *, palochka: str = PALOCHKA) -> str:
    """Return a short Russian note explaining whether ``n`` varies by grammatical class."""
    words = class_variable(n, palochka=palochka)
    return CLASS_NOTE_VARIABLE.format(words=", ".join(words)) if words else CLASS_NOTE_FIXED


def number_to_words(n: int | str, cls: str = "", *, palochka: str = PALOCHKA) -> dict[str, Any]:
    """Structured numeral conversion with the field layout of the PaydaDosh ``number_to_words`` tool.

    ``n`` is an ``int`` or a string of ASCII digits (spaces, NBSP and ``_`` are
    ignored); ``None`` behaves like ``""`` (``"error": "digits_only"``); ``bytes``
    raise :class:`TypeError`.
    """
    if isinstance(n, (bytes, bytearray, memoryview)):
        raise TypeError("expected int or str, got bytes; decode it first")
    raw = "" if n is None else re.sub(r"[\s\u00a0_]", "", str(n))
    if not (raw.isascii() and raw.isdigit()):
        return {"n": raw, "found": False, "error": "digits_only"}
    if len(raw.lstrip("0")) > len(str(MAX_NUMBER)):
        return {"n": raw, "found": False, "error": "too_large", "max": str(MAX_NUMBER)}
    # int() of the stripped string: leading zeros must not hit Python's 4300-digit limit.
    value = int(raw.lstrip("0") or "0")
    cls_clean = cls if cls in CLASS_LETTERS else ""
    card = cardinal(value, palochka=palochka)
    if card is None:
        return {"n": raw, "found": False, "error": "too_large", "max": str(MAX_NUMBER)}
    out: dict[str, Any] = {
        "n": raw,
        "found": True,
        "cardinal": card,
        "ordinal": ordinal(value, palochka=palochka) or "",
    }
    if value in _COLLECTIVE:
        out["collective"] = _apply_palochka(_COLLECTIVE[value], palochka)
    forms = class_forms(value, cls_clean)
    if forms:
        out["class_forms"] = forms
    if cls_clean:
        out["class"] = cls_clean
    variable = class_variable(value, palochka=palochka)
    if variable:
        out["class_variable"] = variable
    out["class_note"] = class_note(value, palochka=palochka)
    return out


__all__ = [
    "MAX_NUMBER",
    "CLASS_LETTERS",
    "cardinal",
    "ordinal",
    "class_forms",
    "class_variable",
    "class_note",
    "number_to_words",
]
