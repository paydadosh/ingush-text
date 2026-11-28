"""Ingush palochka (Ӏ U+04C0 / ӏ U+04CF) normalization and OCR repair.

In Ingush Cyrillic orthography, the palochka is a phonemic letter used both on
its own (glottal/pharyngeal) and inside digraphs (гӀ, кӀ, пӀ, тӀ, хӀ, цӀ, чӀ).
In real-world texts, OCR output, and LLM drafts, users and systems frequently
substitute lookalikes: Latin ``I``, ``l``, ``L``, ``i``, Ukrainian ``І``/``і``,
the digit ``1``, vertical bar ``|``, or ``!``.

Canonical code points used by PaydaDosh:
- **Display**: ``PALOCHKA = "Ӏ"`` (U+04C0, CYRILLIC LETTER PALOCHKA).
- **Index / search**: ``PALOCHKA_LOWER = "ӏ"`` (U+04CF, CYRILLIC SMALL LETTER PALOCHKA).

All functions take ``str`` or ``None`` (``None`` behaves like ``""``); ``bytes``
raise :class:`TypeError`.
"""
from __future__ import annotations

import re
import unicodedata
import weakref
from pathlib import Path
from typing import Any, Callable, Collection

from ._text import as_text

#: Canonical display palochka (U+04C0).
PALOCHKA = "\u04c0"
#: Canonical lowercase palochka for casefolded search/index keys (U+04CF).
PALOCHKA_LOWER = "\u04cf"

_CYR_CLASS = "\u0400-\u04ff\u0500-\u052f"
_CYR_RE = re.compile(rf"[{_CYR_CLASS}]")
_CYR_BASIC_RE = re.compile("[А-Яа-яЁё\u04cf\u04c0]")
_MARKS = "\u0300-\u036f"
_TOKEN_RE = re.compile(rf"[{_CYR_CLASS}A-Za-z0-9!|{_MARKS}]+")

_INGUSH_I_LOOKALIKES = str.maketrans({
    "1": PALOCHKA_LOWER,
    "|": PALOCHKA_LOWER,
    "I": PALOCHKA_LOWER,
    "l": PALOCHKA_LOWER,
    "L": PALOCHKA_LOWER,
})

# Uppercase Cyrillic (basic block and the palochka itself): Latin capital 'L' is a
# lookalike only between two of these ('ГLАЛГLАЙ'); elsewhere it is a real L
# ('Lондон', 'КLасс' stay).
_CYR_UPPER = "\u0400-\u042f\u04c0"
# Display-safe character-gated regexes:
# - A run of letter lookalikes right after Cyrillic ('теIIа' -> 'теӀӀа'; a double
#   palochka is a real Ingush spelling: тӀӀийрг, тоӀӀадаь).
# - A single lookalike right before Cyrillic, not preceded by a Latin letter or by
#   another Ukrainian-I twin. A run of two or more twins glued to a capitalized
#   heading is a Roman numeral ('Корта IIНИКЪ', 'Глава IIВОЖАТЫЙ',
#   'Корта VIIIКХАЙКАНЗА') and is left alone.
# - 'L' only between two uppercase Cyrillic letters (all-caps text).
# - Vertical bar '|' is intentionally excluded here because '||' is a dictionary
#   headword stem separator.
_PAL_LETTER_RE = re.compile(
    rf"(?<=[{_CYR_CLASS}])[Ili\u0456\u0406]+"
    rf"|(?<![A-Za-z\u0456\u0406])[Ili\u0456\u0406](?=[{_CYR_CLASS}])"
    rf"|(?<=[{_CYR_UPPER}])L(?=[{_CYR_UPPER}])"
)
# Digit '1' adjacent to Cyrillic, but never inside a multi-digit number ("1941 шу").
_PAL_DIGIT_RE = re.compile(
    rf"(?<=[{_CYR_CLASS}])1(?!\d)|(?<!\d)1(?=[{_CYR_CLASS}])"
)

# OCR token-level repair tables:
_PAL_ALWAYS = frozenset("\u0406\u0456")
_PAL_LETTER_MID = frozenset("IlLi")
_PAL_MID = frozenset("IlL1i|!")
# Word-final palochka occurs only after these letters (e.g. тӀехьагӀ, дегӀ) and
# is only repaired when confirmed by a wordlist (otherwise trailing '1' may be a footnote).
_PAL_FINAL_AFTER = frozenset("гГкКпПтТцЦчЧхХ")
_LATIN_OR_DIGIT = re.compile(r"[A-Za-z0-9]")


def normalize_palochka_display(text: str) -> str:
    """Repair palochka lookalikes in display text without corrupting numbers or Latin.

    Replaces lowercase ``ӏ`` (U+04CF) with ``Ӏ`` (U+04C0) everywhere, and converts
    letter lookalikes (``I``, ``l``, ``i``, ``і``, ``І``) or digit ``1`` only
    when immediately adjacent to Cyrillic characters (Latin ``L`` only between two
    uppercase Cyrillic letters, ``ГLАЛГLАЙ``) (protecting numbers like
    ``1941 шу``, Latin text like ``Jack London 1941``, Roman numerals glued to a
    heading like ``VIIIКХАЙКАНЗА`` or ``IIНИКЪ``, and dictionary markers ``||``).
    A run of lookalikes after Cyrillic becomes a double palochka (``теIIа`` ->
    ``теӀӀа``). A Roman numeral written with Cyrillic ``Х`` (``ХII``) cannot be
    told apart from a word and is converted.

    >>> normalize_palochka_display("шоллагIа")
    'шоллагӀа'
    >>> normalize_palochka_display("г1улакхаш")
    'гӀулакхаш'
    >>> normalize_palochka_display("1941 шу")
    '1941 шу'
    >>> normalize_palochka_display("Jack London 1941")
    'Jack London 1941'
    """
    text = as_text(text)
    if not text:
        return ""
    text = text.replace(PALOCHKA_LOWER, PALOCHKA)
    text = _PAL_LETTER_RE.sub(lambda m: PALOCHKA * len(m.group(0)), text)
    text = _PAL_DIGIT_RE.sub(PALOCHKA, text)
    return text


def normalize_palochka_index(text: str) -> str:
    """Aggressively normalize palochka variants to ``ӏ`` (U+04CF) for search indexes.

    ``Ӏ`` (U+04C0) is always converted to ``ӏ`` (U+04CF). Lookalikes ``1``, ``|``,
    ``I``, ``l``, ``L`` are converted whenever the string contains any Cyrillic
    character. Because this gate is string-wide (converting ``"1941 шу"`` to
    ``"ӏ94ӏ шу"``), use :func:`normalize_palochka_display` for display text.
    """
    text = as_text(text)
    if not text:
        return ""
    text = text.replace(PALOCHKA, PALOCHKA_LOWER)
    if _CYR_BASIC_RE.search(text):
        text = text.translate(_INGUSH_I_LOOKALIKES)
    return text


def wordlist_key(word: str) -> str:
    """Normalize a word for dictionary/wordlist lookup (lowercase, ``ӏ``, no stress).

    Preserves ``й`` (combining breve U+0306) and ``ё`` (combining diaeresis U+0308).
    """
    word = as_text(word)
    w = unicodedata.normalize("NFD", word)
    w = "".join(c for c in w if not unicodedata.combining(c) or c in "\u0306\u0308")
    w = unicodedata.normalize("NFC", w)
    return w.replace(PALOCHKA, PALOCHKA_LOWER).lower().replace(PALOCHKA, PALOCHKA_LOWER)


class _WordKeys(frozenset):
    """A frozenset whose entries are already :func:`wordlist_key` keys."""

    __slots__ = ()


# id(frozenset passed as ``known``) -> (weak reference to it, its wordlist_key keys).
# Looked up by identity: equality of two big frozensets is itself O(n).
_KEYS_CACHE: dict[int, tuple["weakref.ref[frozenset[str]]", "_WordKeys"]] = {}


def _frozenset_keys(known: frozenset[str]) -> "_WordKeys":
    key_id = id(known)
    hit = _KEYS_CACHE.get(key_id)
    if hit is not None and hit[0]() is known:
        return hit[1]
    keys = _WordKeys(wordlist_key(w) for w in known if w)

    def _drop(ref: "weakref.ref[frozenset[str]]") -> None:
        if _KEYS_CACHE.get(key_id, (None,))[0] is ref:
            del _KEYS_CACHE[key_id]

    _KEYS_CACHE[key_id] = (weakref.ref(known, _drop), keys)
    return keys


def load_wordlist(path: str | Path | None = None) -> frozenset[str] | None:
    """Load a plain word list or Hunspell ``.dic`` file into ``wordlist_key`` keys.

    Ignores blank lines, ``#`` comments, a leading Hunspell entry-count line,
    and affix flags after ``/``.

    The package ships no word list, so ``path=None`` (or ``""``) returns ``None``;
    a missing file also returns ``None``. ``None`` can be passed straight to
    :func:`fix_palochka` as ``known`` (word-final palochka is then left as is).
    Other I/O errors (permissions, decoding) are raised.
    """
    if path is None or (isinstance(path, str) and not path.strip()):
        return None
    p = Path(path)
    words: set[str] = set()
    try:
        fh = p.open(encoding="utf-8")
    except FileNotFoundError:
        return None
    with fh:
        first = True
        for raw in fh:
            line = raw.strip()
            if first:
                first = False
                if line.isdigit():
                    continue
            if line and not line.startswith("#"):
                words.add(wordlist_key(line.split("/", 1)[0]))
    return _WordKeys(words)


def _as_known_predicate(
    known: Callable[[str], bool] | Collection[str] | None,
) -> Callable[[str], bool] | None:
    if known is None:
        return None
    if callable(known):
        return known
    if isinstance(known, (str, bytes)):
        raise TypeError("known must be a callable or collection of words, not str/bytes")
    if isinstance(known, _WordKeys):
        # load_wordlist() result: the entries already are wordlist_key keys.
        keys: frozenset[str] = known
    elif isinstance(known, frozenset):
        # Immutable, so its keys are computed once and reused across calls.
        keys = _frozenset_keys(known)
    else:
        # Mutable collections (set, list, dict keys) may change between calls and
        # are re-keyed on every call: pass a frozenset or a predicate for big lists.
        keys = frozenset(wordlist_key(w) for w in known if w)
    return lambda w: wordlist_key(w) in keys


def _is_cyr(ch: str) -> bool:
    return bool(ch) and bool(_CYR_RE.match(ch))


def _is_cyr_upper(ch: str) -> bool:
    return _is_cyr(ch) and (ch.isupper() or ch == PALOCHKA)


def _fix_token(tok: str, known: Callable[[str], bool] | None) -> str:
    if not _CYR_RE.search(tok):
        return tok
    n = len(tok)
    out = list(tok)
    final_positions: list[int] = []
    run_end, run_hits_cyr = -1, False
    for k, ch in enumerate(tok):
        prev = out[k - 1] if k > 0 else ""
        nxt = tok[k + 1] if k + 1 < n else ""
        prev_c, next_c = _is_cyr(prev), _is_cyr(nxt)
        if ch in _PAL_ALWAYS and (prev_c or next_c):
            out[k] = PALOCHKA
            continue
        if ch not in _PAL_MID:
            continue
        # Latin 'L' is a lookalike only in all-caps text ('ГLАЛГLАЙ'), not in 'Lондон'
        if ch == "L" and not (_is_cyr_upper(prev) and _is_cyr_upper(nxt)):
            continue
        # '||' is a dictionary separator, '!!' is punctuation — never palochka
        if ch in "|!" and (prev in ("|", "!") or nxt in ("|", "!")):
            continue
        # Protect verse breaks ('вахар|ДӀадаьккхар') and missing spaces ('Дика!Хьо')
        if ch in "|!" and prev_c and next_c and prev.islower() and nxt.isupper():
            continue
        # '|' / '!' opening a token is never repaired, as on PaydaDosh: before a
        # consonant it is not a palochka ('ер |сога', '!хьо'), and before a vowel
        # it may be a verse break or punctuation.
        if ch in "|!" and k == 0:
            continue
        # Look ahead across consecutive letter lookalikes (e.g. 'тIIирг', 'теIIа').
        # The end of the run is found once and reused for the rest of the run, so a
        # long run stays linear ('а' + 'I' * 100000 + 'б').
        next_eff_c = next_c
        if not next_eff_c and ch in _PAL_LETTER_MID and prev_c:
            if k >= run_end:
                m = k + 1
                while m < n and tok[m] in _PAL_LETTER_MID:
                    m += 1
                run_end, run_hits_cyr = m, m < n and _is_cyr(tok[m])
            next_eff_c = run_hits_cyr
        if prev_c and next_eff_c:
            # Word-medial: г1ала, гIалгIай, тIIирг, теIIа
            out[k] = PALOCHKA
        elif next_c and not prev_c and not _LATIN_OR_DIGIT.match(prev or " "):
            # Word-initial before Cyrillic: 1аьла, Iовдал (protects VIIIКХАЙ / 1941г)
            out[k] = PALOCHKA
        elif prev_c and not next_c and ch not in "!|" and prev in _PAL_FINAL_AFTER:
            # Word-final: only applied if confirmed by the wordlist
            final_positions.append(k)
    if final_positions:
        cand = list(out)
        for k in final_positions:
            cand[k] = PALOCHKA
        cand_s = "".join(cand).replace(PALOCHKA_LOWER, PALOCHKA)
        if known is not None and known(cand_s):
            out = cand
    return "".join(out)


def fix_palochka(
    text: str,
    known: Callable[[str], bool] | Collection[str] | None = None,
) -> tuple[str, list[dict[str, Any]]]:
    """Deterministically repair palochka lookalikes in OCR or raw Ingush text.

    Converts ``I``, ``l``, ``1``, ``i``, ``|``, ``!``, ``І``, ``і`` adjacent to
    Cyrillic into ``Ӏ`` (U+04C0), and replaces ``ӏ`` (U+04CF) with ``Ӏ`` (U+04C0).
    Latin ``L`` is converted only between two uppercase Cyrillic letters
    (``ГLАЛГLАЙ``).

    - Word-medial (between Cyrillic) and word-initial (before Cyrillic, not
      preceded by Latin/digit) positions are repaired unconditionally.
    - Word-final positions after ``г/к/п/т/ц/ч/х`` are repaired **only** when
      ``known`` confirms the resulting word (to avoid turning footnote markers
      like ``1`` into palochkas).
    - ``|`` and ``!`` are never repaired next to another ``|``/``!`` (``||``,
      ``!!``), at the end of a token, between a lowercase and an uppercase
      letter (verse breaks ``вахар|ДӀадаьккхар``, missing spaces ``Дика!Хьо``),
      or at the start of a token (``ер |сога``, ``!хьо``, ``|овдал`` stay as
      they are; the PaydaDosh site does the same). Between two Cyrillic letters
      they are repaired (``ц!и`` -> ``цӀи``). These are heuristics, not a
      guarantee: check the returned ``fixes``.

    Args:
        text: Input string.
        known: Optional predicate ``(word: str) -> bool`` or collection of known
            words (automatically normalized via :func:`wordlist_key`). The
            result of :func:`load_wordlist` is used as is; any other frozenset
            is normalized once and cached; a mutable collection (``set``,
            ``list``) is normalized on every call, so for a big word list pass a
            frozenset or a predicate.

    Returns:
        ``(fixed_text, fixes)``, where each entry of ``fixes`` is
        ``{"from": original_token, "to": fixed_token, "known": bool}``.
    """
    text = as_text(text)
    if not text:
        return "", []
    pred = _as_known_predicate(known)
    fixes: list[dict[str, Any]] = []

    def _sub(m: re.Match[str]) -> str:
        tok = m.group(0)
        fixed = _fix_token(tok, pred)
        if fixed != tok:
            fixed_disp = fixed.replace(PALOCHKA_LOWER, PALOCHKA)
            fixes.append({"from": tok, "to": fixed_disp, "known": bool(pred and pred(fixed_disp))})
            return fixed_disp
        return fixed

    out = _TOKEN_RE.sub(_sub, text)
    return out.replace(PALOCHKA_LOWER, PALOCHKA), fixes


def fix_palochka_text(
    text: str,
    known: Callable[[str], bool] | Collection[str] | None = None,
) -> str:
    """Convenience wrapper around :func:`fix_palochka` returning only the fixed text."""
    return fix_palochka(text, known=known)[0]


__all__ = [
    "PALOCHKA",
    "PALOCHKA_LOWER",
    "normalize_palochka_display",
    "normalize_palochka_index",
    "wordlist_key",
    "load_wordlist",
    "fix_palochka",
    "fix_palochka_text",
]
