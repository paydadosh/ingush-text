"""Ingush text normalization: stress marks, homoglyphs, search and index keys.

The search and index keys (``normalize_for_index``, ``normalize_for_search``,
``normalize_definition_safe``) follow the rules used by PaydaDosh
(https://paydadosh.ru); ``tests/test_parity.py`` checks them against reference
outputs of the site code on real dictionary and corpus strings.
"""
from __future__ import annotations

import re
import unicodedata

from ._text import as_text
from .palochka import (
    normalize_palochka_display,
    normalize_palochka_index,
)

_COMBINING_MARK_RE = re.compile("[\u0300-\u036f\u0483-\u0489]")
_LATIN_RE = re.compile("[A-Za-z\u00c0-\u02af\u1e00-\u1eff]")
_CYRILLIC_RE = re.compile("[А-Яа-яЁё\u04cf\u04c0]")

# Pedagogical stress, vowel-length, and brevity marks safe to remove in NFD
# without decomposing Cyrillic letters 'й' (и + U+0306) or 'ё' (е + U+0308).
# U+0300 grave, U+0301 acute, U+0340/0341 tone marks, U+030C caron, U+0304 macron,
# U+0302 circumflex.
_STRESS_MARKS_RE = re.compile("[\u0300\u0301\u0340\u0341\u030c\u0304\u0302]")

# Precomposed brevity vowels from older printed dictionaries (folded individually
# so combining breve/diaeresis are never stripped from 'й'/'ё').
_SHORT_VOWEL_LETTERS = {
    "\u04d1": "а",  # ӑ
    "\u04d0": "А",  # Ӑ
    "\u04d3": "а",  # ӓ
    "\u04d2": "А",  # Ӓ
}

_LATIN_HOMOGLYPH_TO_CYRILLIC = str.maketrans({
    "a": "а", "c": "с", "e": "е", "o": "о", "p": "р", "x": "х", "y": "у",
    "A": "А", "B": "В", "C": "С", "E": "Е", "H": "Н", "K": "К",
    "M": "М", "O": "О", "P": "Р", "T": "Т", "X": "Х", "Y": "У",
    "I": "\u04cf", "l": "\u04cf", "L": "\u04cf", "i": "\u04cf",
})

_OCR_LAT2CYR = str.maketrans("AaBEeKkMHOoPpCcTXxyIl", "АаВЕеКкМНОоРрСсТХху\u04c0\u04c0")
_OCR_LOOKALIKE = frozenset("AaBEeKkMHOoPpCcTXxyIl")
_OCR_WORD_RE = re.compile(r"[A-Za-zА-Яа-яЁё\u04c0\u04cf]+")
_OCR_CYR_RE = re.compile(r"[а-яА-ЯЁё\u04c0\u04cf]")
_OCR_LAT_RE = re.compile(r"[A-Za-z]")


def norm_space(text: str) -> str:
    """Collapse consecutive whitespace into single spaces and strip ends."""
    text = as_text(text)
    if not text:
        return ""
    return " ".join(text.split())


def normalize_separators(text: str) -> str:
    """Convert Unicode dash/hyphen variants into ASCII hyphen ``-``."""
    text = as_text(text)
    if not text:
        return ""
    return re.sub("[\u2010\u2011\u2012\u2013\u2014\u2015]", "-", text)


def remove_double_pipes(text: str) -> str:
    """Remove dictionary stem-boundary markers ``||``."""
    text = as_text(text)
    if not text:
        return ""
    return text.replace("||", "")


def strip_accents_latin_only(text: str) -> str:
    """Strip combining diacritics from Latin characters while keeping Cyrillic intact."""
    text = as_text(text)
    if not text:
        return ""
    text = unicodedata.normalize("NFC", text)
    result: list[str] = []
    prev_latin = False
    for ch in text:
        if ch == "\u04cf" or _CYRILLIC_RE.match(ch):
            result.append(ch)
            prev_latin = False
            continue
        if _LATIN_RE.match(ch):
            decomposed = unicodedata.normalize("NFD", ch)
            result.append(_COMBINING_MARK_RE.sub("", decomposed))
            prev_latin = True
            continue
        if prev_latin and _COMBINING_MARK_RE.match(ch):
            continue
        result.append(ch)
        prev_latin = False
    return unicodedata.normalize("NFC", "".join(result))


def strip_stress(text: str) -> str:
    """Remove stress, vowel-length, and brevity marks without damaging ``й`` or ``ё``.

    Strips acute (U+0301), grave (U+0300), macron (U+0304), caron (U+030C),
    circumflex (U+0302), and brevity letters (``ӑ``/``ӓ`` in NFC or NFD).
    Preserves ``й``, ``ё``, and the palochka ``Ӏ``/``ӏ``.

    >>> strip_stress("да́ха")
    'даха'
    >>> strip_stress("гӀалгӀай")
    'гӀалгӀай'
    >>> strip_stress("актёр")
    'актёр'
    """
    text = as_text(text)
    if not text:
        return ""
    text = unicodedata.normalize("NFC", text)
    if any(ch in _SHORT_VOWEL_LETTERS for ch in text):
        text = "".join(_SHORT_VOWEL_LETTERS.get(ch, ch) for ch in text)
    decomposed = unicodedata.normalize("NFD", text)
    decomposed = _STRESS_MARKS_RE.sub("", decomposed)
    return unicodedata.normalize("NFC", decomposed)


def drop_latin_if_cyrillic_present(text: str) -> str:
    """Drop Latin letters when Cyrillic is also present in the string."""
    text = as_text(text)
    if not text:
        return ""
    if _CYRILLIC_RE.search(text):
        text = _LATIN_RE.sub("", text)
        text = norm_space(text)
    return text


def fold_latin_homoglyphs(text: str) -> str:
    """Convert Latin visual homoglyphs to Cyrillic only if no non-homoglyph Latin remains.

    Fixes mixed OCR/keyboard strings like ``"écap"`` -> ``"есар"`` or ``"IaIa"`` -> ``"ӏаӏа"``,
    while leaving genuine Latin words like ``"hello"`` untouched.
    """
    text = as_text(text)
    if not text:
        return ""
    if not _LATIN_RE.search(text):
        return text
    stripped = strip_accents_latin_only(text)
    folded = stripped.translate(_LATIN_HOMOGLYPH_TO_CYRILLIC)
    if _LATIN_RE.search(folded):
        return text
    return folded


def fold_ocr_lookalikes(text: str) -> str:
    """Repair OCR Latin-homoglyph contamination and Kazakh ``Қ/қ`` in Cyrillic lines.

    Converts ``Қ``/``қ`` (U+049A/U+049B) to ``К``/``к``. For each token containing
    only Cyrillic and visual Latin lookalikes (``AaBEeKkMHOoPpCcTXxyIl``), converts
    the lookalikes to Cyrillic (with ``I``/``l`` -> ``Ӏ``) if the token is mixed
    Cyrillic+Latin, or if the line is predominantly Cyrillic and ``len(token) >= 3``.
    Genuine Latin words are left untouched.
    """
    text = as_text(text)
    if not text:
        return ""
    text = text.replace("\u049a", "К").replace("\u049b", "к")
    cyr = len(_OCR_CYR_RE.findall(text))
    lat = len(_OCR_LAT_RE.findall(text))
    cyr_line = cyr >= lat and cyr > 0

    def _fix(m: re.Match[str]) -> str:
        w = m.group(0)
        if not _OCR_LAT_RE.search(w):
            return w
        mixed = bool(_OCR_CYR_RE.search(w))
        all_look = all(c in _OCR_LOOKALIKE or not ("A" <= c <= "z") for c in w)
        if (mixed or (cyr_line and len(w) >= 3)) and all_look:
            return w.translate(_OCR_LAT2CYR)
        return w

    return _OCR_WORD_RE.sub(_fix, text)


def normalize_for_search(text: str, *, drop_pipes: bool = True) -> str:
    """Aggressive search-query normalization (PaydaDosh search rules).

    Normalizes palochka to ``ӏ`` (U+04CF), folds ``ё`` -> ``е``, strips stress,
    punctuation, brackets, digits, and dashes, folds Latin homoglyphs, and
    returns casefolded single-spaced text.
    """
    text = as_text(text)
    if not text:
        return ""
    text = norm_space(text)
    text = normalize_separators(text)
    if drop_pipes:
        text = remove_double_pipes(text)
    text = normalize_palochka_index(text)
    text = text.replace("ё", "е").replace("Ё", "Е")
    text = strip_stress(text)
    text = text.replace("(", " ").replace(")", " ")
    text = text.replace("{", " ").replace("}", " ")
    text = text.replace("[", " ").replace("]", " ")
    text = re.sub("[~,:;\u2010\u2011\u2012\u2013\u2014\u2026!?.\"'«»/\\\\]", " ", text)
    text = re.sub(r"\d+", " ", text)
    text = text.replace("-", " ")
    text = re.sub("[^A-Za-zА-Яа-яЁё\u04cf\u04c0\u00c0-\u02af\u1e00-\u1eff]+", " ", text)
    text = fold_latin_homoglyphs(text)
    text = strip_accents_latin_only(text)
    text = drop_latin_if_cyrillic_present(text)
    return norm_space(text).casefold()


def normalize_for_index(text: str) -> str:
    """Soft headword/form index normalization (PaydaDosh ``term_norm`` rules).

    Normalizes whitespace, dashes, ``||``, palochka (to ``ӏ`` U+04CF), ``ё`` -> ``е``,
    stress marks, and Latin homoglyphs, then casefolds. Preserves punctuation/digits
    that belong to lexical entries.
    """
    text = as_text(text)
    if not text:
        return ""
    text = norm_space(text)
    text = normalize_separators(text)
    text = remove_double_pipes(text)
    text = normalize_palochka_index(text)
    text = text.replace("ё", "е").replace("Ё", "Е")
    text = strip_stress(text)
    text = fold_latin_homoglyphs(text)
    text = drop_latin_if_cyrillic_present(text)
    if not _CYRILLIC_RE.search(text):
        text = strip_accents_latin_only(text)
    return norm_space(text).casefold()


def clean_for_display(text: str) -> str:
    """Light display cleanup: ASCII hyphens, no ``||``, display palochka ``Ӏ``, single spaces.

    Preserves numbers (``1941 шу``) and Latin text (``Jack London``). Note: the
    PaydaDosh function of the same name produces the *index* palochka ``ӏ``; this
    one is display-oriented and does not reproduce it.
    """
    text = as_text(text)
    if not text:
        return ""
    text = normalize_separators(text)
    text = remove_double_pipes(text)
    text = normalize_palochka_display(text)
    return norm_space(text)


def clean_text(text: str) -> str:
    """Clean Ingush text for NLP/MT datasets: display palochka ``Ӏ``, no stress, single spaces."""
    text = as_text(text)
    if not text:
        return ""
    text = text.replace("\r", "")
    text = strip_stress(normalize_palochka_display(text))
    return norm_space(text)


def normalize_definition_safe(text: str) -> str:
    """Lowercase normalization for dictionary definitions without stripping structure."""
    text = as_text(text)
    if not text:
        return ""
    text = norm_space(text)
    text = normalize_palochka_index(text)
    text = remove_double_pipes(text)
    text = text.replace("ё", "е").replace("Ё", "Е")
    return text.lower()


def is_latin_heavy(text: str) -> bool:
    """Return True if ``text`` contains Latin letters and no Cyrillic."""
    text = as_text(text)
    if not text:
        return False
    return bool(_LATIN_RE.search(text)) and not bool(_CYRILLIC_RE.search(text))


__all__ = [
    "norm_space",
    "strip_stress",
    "strip_accents_latin_only",
    "fold_latin_homoglyphs",
    "fold_ocr_lookalikes",
    "normalize_for_search",
    "normalize_for_index",
    "normalize_definition_safe",
    "clean_for_display",
    "clean_text",
    "is_latin_heavy",
]
