"""Ingush 46-letter alphabet, digraph segmentation, collation keys, syllables, and masks.

Based on standard Ingush orthography (Gandaloeva 1988, pp. 5-9; Ozdoev & Ozdoev 2003,
pp. 3-4, §135):
- 46 letters in alphabetical order, including 12 digraphs:
  ``аь гӏ кх къ кӏ пӏ тӏ хь хӏ цӏ чӏ яь``.
- 12 vowels (``а аь е ё и о у ы э ю я яь``), 32 consonants (including ``й`` and ``ӏ``),
  and 2 modifier signs (``ъ``, ``ь``).
- Greedy digraph parsing with one split rule: ``кхь`` = ``к`` + ``хь`` (e.g. ``лакхье``).
- Each letter maps to a single Private Use Area code point (``U+E000 + index``; long
  vowels to ``U+E040 + index``), making string comparison equal to Ingush alphabetical
  collation and single-letter wildcards exact.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

from ._text import as_text
from .palochka import PALOCHKA, PALOCHKA_LOWER

LETTERS_RULE = "v1"
_PAL = PALOCHKA_LOWER          # ӏ U+04CF — palochka inside keys
_PAL_DISPLAY = PALOCHKA        # Ӏ U+04C0 — palochka in decoded display text
LONG_MARK = "\u0301"    # combining acute marking long vowels

ALPHABET: tuple[str, ...] = (
    "а", "аь", "б", "в", "г", "г\u04cf", "д", "е", "ё", "ж", "з", "и", "й", "к",
    "кх", "къ", "к\u04cf", "л", "м", "н", "о", "п", "п\u04cf", "р", "с", "т", "т\u04cf", "у",
    "ф", "х", "хь", "х\u04cf", "ц", "ц\u04cf", "ч", "ч\u04cf", "ш", "щ", "ъ", "ы", "ь", "э",
    "ю", "я", "яь", "\u04cf",
)
DIGRAPHS: frozenset[str] = frozenset(x for x in ALPHABET if len(x) == 2)
VOWELS: frozenset[str] = frozenset(("а", "аь", "е", "ё", "и", "о", "у", "ы", "э", "ю", "я", "яь"))
SIGNS: frozenset[str] = frozenset(("ъ", "ь"))
CONSONANTS: frozenset[str] = frozenset(ALPHABET) - VOWELS - SIGNS
SEPARATORS: frozenset[str] = frozenset((" ", "-"))
LETTER_INDEX: dict[str, int] = {x: i for i, x in enumerate(ALPHABET)}

_BASE, _LONG_BASE = 0xE000, 0xE040
CODE: dict[str, str] = {x: chr(_BASE + i) for i, x in enumerate(ALPHABET)}
LONG_CODE: dict[str, str] = {x: chr(_LONG_BASE + LETTER_INDEX[x]) for x in VOWELS}
_DECODE: dict[str, str] = {c: x for x, c in CODE.items()}
_DECODE.update({c: x[0] + LONG_MARK + x[1:] for x, c in LONG_CODE.items()})
_LONG_TO_SHORT: dict[str, str] = {c: CODE[x] for x, c in LONG_CODE.items()}

ALL_CODES: frozenset[str] = frozenset(CODE.values()) | frozenset(LONG_CODE.values())
VOWEL_CODES: frozenset[str] = frozenset(CODE[x] for x in VOWELS) | frozenset(LONG_CODE.values())
CONSONANT_CODES: frozenset[str] = frozenset(CODE[x] for x in CONSONANTS)

_PAL_TWINS = str.maketrans({c: _PAL for c in "\u04c01|IlLi\u0456\u0406"})
_LAT_UPPER = str.maketrans({
    "A": "А", "B": "В", "C": "С", "E": "Е", "H": "Н", "K": "К", "M": "М", "O": "О",
    "P": "Р", "T": "Т", "X": "Х", "Y": "У",
})
_LAT_LOWER = str.maketrans({
    "a": "а", "c": "с", "e": "е", "o": "о", "p": "р", "x": "х", "y": "у", "k": "к",
    "ё": "е", "\u04d1": "а", "\u04d3": "а",
    "\u03bf": "о", "\u03b1": "а", "\u03b5": "е",  # Greek OCR homoglyphs ο, α, ε
})
_LENGTH_MARKS = frozenset("\u0301\u0304")
_DROP_MARKS = frozenset("\u0300\u0302\u030c\u0340\u0341\u030f")
_KEEP_COMPOSED = frozenset("йЙёЁ")
DASHES = frozenset("\u2014\u2013")


def fold(text: str, *, keep_length: bool = False) -> str:
    """Fold Ingush text for alphabet parsing: lowercase, ``ӏ``, homoglyphs, ``ё`` -> ``е``.

    Set ``keep_length=True`` to retain vowel-length marks (acute/macron -> U+0301).
    """
    text = as_text(text)
    if not text:
        return ""
    s = unicodedata.normalize("NFC", text).translate(_PAL_TWINS).translate(_LAT_UPPER).lower()
    s = s.translate(_PAL_TWINS).translate(_LAT_LOWER)
    out: list[str] = []
    for ch in s:
        if unicodedata.combining(ch) or ch in _LENGTH_MARKS or ch in _DROP_MARKS:
            if keep_length and ch in _LENGTH_MARKS and out and out[-1] != LONG_MARK:
                out.append(LONG_MARK)
            continue
        if ch not in _KEEP_COMPOSED and len(unicodedata.normalize("NFD", ch)) > 1:
            base, *marks = unicodedata.normalize("NFD", ch)
            out.append(base.translate(_LAT_LOWER))
            if keep_length and any(m in _LENGTH_MARKS for m in marks):
                out.append(LONG_MARK)
            continue
        out.append(ch)
    return "".join(out)


def letters(text: str, *, keep_length: bool = False, folded: bool = False) -> list[str]:
    """Split text into Ingush alphabet letters (recognizing the 12 digraphs).

    >>> letters("гӀара")
    ['гӏ', 'а', 'р', 'а']
    >>> letters("лоам")
    ['л', 'о', 'а', 'м']
    >>> letters("лакхье")
    ['л', 'а', 'к', 'хь', 'е']
    """
    text = as_text(text)
    s = text if folded else fold(text, keep_length=keep_length)
    out: list[str] = []
    i, n = 0, len(s)
    while i < n:
        ch = s[i]
        if ch == LONG_MARK:
            if out and out[-1] in VOWELS:
                out[-1] += LONG_MARK
            i += 1
            continue
        two = s[i : i + 2]
        if s[i + 1 : i + 2] == LONG_MARK and (ch + s[i + 2 : i + 3]) in (DIGRAPHS & VOWELS):
            out.append(ch + s[i + 2] + LONG_MARK)
            i += 3
            continue
        if two in DIGRAPHS and not (two == "кх" and s[i + 2 : i + 3] == "ь"):
            out.append(two)
            i += 2
            continue
        out.append(ch)
        i += 1
    return out


def _code_of(letter: str) -> str | None:
    if letter.endswith(LONG_MARK):
        return LONG_CODE.get(letter[:-1])
    return CODE.get(letter)


_FAST_OK = re.compile(r"[а-я\u04cf \-]*")
_TOKEN_RX = re.compile(r"кх(?!ь)|" + "|".join(sorted(DIGRAPHS - {"кх"})) + r"|[\s\S]")
_ENC = dict(CODE)
_ENC.update({" ": " ", "-": "-"})
_SEP_RUN = re.compile(r"[ \-]{2,}")


def _sep_run(m: re.Match[str]) -> str:
    return "-" if "-" in m.group() else " "


def encode(text: str, *, keep_length: bool = False) -> str:
    """Encode text into a single-char-per-Ingush-letter PUA key for collation and masks."""
    text = as_text(text)
    if not text:
        return ""
    if not keep_length and _FAST_OK.fullmatch(text):
        enc = _ENC
        key = "".join([enc.get(t, " ") for t in _TOKEN_RX.findall(text)])
        if " " in key or "-" in key:
            key = _SEP_RUN.sub(_sep_run, key).strip(" -")
        return key
    out: list[str] = []
    for x in letters(text, keep_length=keep_length):
        c = _code_of(x)
        if c is None:
            c = "-" if x == "-" or x in DASHES else " "
            if out and out[-1] in SEPARATORS:
                if c == "-":
                    out[-1] = "-"
                continue
        out.append(c)
    return "".join(out).strip(" -")


def decode(key: str, *, display: bool = True) -> str:
    """Decode a PUA key back into Ingush Cyrillic text (``Ӏ`` when ``display=True``)."""
    key = as_text(key)
    s = "".join(_DECODE.get(c, c) for c in key or "")
    return s.replace(_PAL, _PAL_DISPLAY) if display else s


def strip_length(key: str) -> str:
    """Strip vowel-length encoding from a PUA key."""
    key = as_text(key)
    return "".join(_LONG_TO_SHORT.get(c, c) for c in key or "")


def n_letters(key: str) -> int:
    """Count Ingush letters in an encoded PUA key (excluding spaces and hyphens)."""
    key = as_text(key)
    return len(key or "") - (key or "").count(" ") - (key or "").count("-")


_VOWEL_RUN = re.compile("[" + "".join(sorted(VOWEL_CODES)) + "]+")
_IOTATED = frozenset(c for x in ("е", "ё", "ю", "я", "яь") for c in (CODE[x], LONG_CODE[x]))
_E_CODES = frozenset((CODE["е"], LONG_CODE["е"]))
_I_CODES = frozenset((CODE["и"], LONG_CODE["и"]))


def syllables(text_or_key: str, *, is_key: bool = False) -> int:
    """Count syllables: vowel runs count as one syllable (``лоам`` = 1), except
    iotated ``е/ё/ю/я/яь`` after a vowel starts a new syllable (``ие`` stays 1).
    """
    text_or_key = as_text(text_or_key)
    key = text_or_key if is_key else encode(text_or_key)
    n = 0
    for run in _VOWEL_RUN.findall(key or ""):
        n += 1
        for prev, c in zip(run, run[1:]):
            if c in _IOTATED and not (c in _E_CODES and prev in _I_CODES):
                n += 1
    return n


def last_letter_class(text: str) -> str:
    """Return ``'V'`` (vowel), ``'C'`` (consonant), ``'S'`` (``ъ``/``ь``), or ``''``."""
    key = encode(text)
    if not key:
        return ""
    c = key[-1]
    return "V" if c in VOWEL_CODES else "C" if c in CONSONANT_CODES else "S" if c not in SEPARATORS else ""


def sort_key(text: str) -> str:
    """Ingush alphabetical collation key (46-letter order: ``а < аь < б ... < ӏ``)."""
    return encode(text)


def rev_key(text: str) -> str:
    """Reverse-dictionary sort key (letters from the end of the word)."""
    return encode(text)[::-1]


# ── Pattern masks ────────────────────────────────────────────────────────────

class MaskError(ValueError):
    """Invalid pattern mask with a human-readable hint."""

    def __init__(self, message: str, hint: str = ""):
        super().__init__(message)
        self.message = message
        self.hint = hint


_FOREIGN_HINTS = {
    "@": "одна буква в маске — «?»",
    ",": "любое число букв — «*», с пробелами — «**»",
    "%": "любое число букв — «*»",
    "_": "одна буква — «?»",
    ".": "одна буква — «?», любое число букв — «*»",
}
_SPECIAL = frozenset("*?<>[]")
LIT, CLS, STAR, ANY, SEP = "L", "C", "*", "**", "S"


@dataclass(frozen=True)
class Tok:
    kind: str
    chars: frozenset[str] = frozenset()
    text: str = ""
    has_long: bool = False

    def ok(self, c: str) -> bool:
        return c in self.chars


def _cls_text(codes: frozenset[str]) -> str:
    items = [decode(c, display=False) for c in sorted(codes)]
    out = ""
    for x in items:
        if out and (out[-1] + x[0]) in DIGRAPHS | {"кх"}:
            out += " "
        out += x
    return out.replace(_PAL, _PAL_DISPLAY)


def _tokenize_mask(mask: str, length: bool) -> list[Tok]:
    s = fold(mask, keep_length=length).strip()
    toks: list[Tok] = []
    i, n = 0, len(s)
    while i < n:
        ch = s[i]
        if ch == "*":
            j = i
            while j < n and s[j] == "*":
                j += 1
            kind = ANY if j - i >= 2 else STAR
            if toks and toks[-1].kind in (STAR, ANY):
                kind = ANY if ANY in (kind, toks[-1].kind) else STAR
                toks[-1] = Tok(kind, text=kind)
            else:
                toks.append(Tok(kind, text=kind))
            i = j
            continue
        if ch == "?":
            toks.append(Tok(CLS, ALL_CODES, "?"))
        elif ch == "<":
            toks.append(Tok(CLS, VOWEL_CODES, "<"))
        elif ch == ">":
            toks.append(Tok(CLS, CONSONANT_CODES, ">"))
        elif ch == "[":
            j = s.find("]", i + 1)
            if j < 0:
                raise MaskError("Не закрыта скобка «[».", "Набор букв пишется в скобках: [рл], [^аи].")
            inner = s[i + 1 : j]
            neg = inner.startswith("^")
            if neg:
                inner = inner[1:]
            codes: set[str] = set()
            for part in inner.split():
                for x in letters(part, keep_length=length, folded=True):
                    c = _code_of(x)
                    if c is None:
                        raise MaskError(f"В скобках «{x}» — не буква.", "В скобках — только буквы: [рл], [к х].")
                    codes.add(c)
            if not codes:
                raise MaskError("Пустые скобки «[]».", "В скобках нужна хотя бы одна буква: [рл].")
            chosen = frozenset(ALL_CODES - codes) if neg else frozenset(codes)
            toks.append(
                Tok(
                    CLS,
                    chosen,
                    f"[{'^' if neg else ''}{_cls_text(frozenset(codes))}]",
                    has_long=any(c in _LONG_TO_SHORT for c in codes),
                )
            )
            i = j + 1
            continue
        elif ch == "]":
            raise MaskError("Лишняя скобка «]».", "Набор букв пишется в скобках: [рл].")
        elif ch in SEPARATORS or ch in DASHES:
            sep = "-" if ch in DASHES else ch
            if toks and toks[-1].kind == SEP:
                if sep == "-":
                    toks[-1] = Tok(SEP, frozenset("-"), "-")
            else:
                toks.append(Tok(SEP, frozenset(sep), sep))
        elif ch in _FOREIGN_HINTS:
            raise MaskError(f"Знак «{ch}» в маске не используется.", _FOREIGN_HINTS[ch])
        else:
            j = i
            while (
                j < n
                and s[j] not in _SPECIAL
                and s[j] not in SEPARATORS
                and s[j] not in DASHES
                and s[j] not in _FOREIGN_HINTS
            ):
                j += 1
            for x in letters(s[i:j], keep_length=length, folded=True):
                c = _code_of(x)
                if c is None:
                    raise MaskError(
                        f"Знак «{x}» в маске не используется.",
                        "Маска — это буквы и знаки ? * ** < > [ ].",
                    )
                toks.append(Tok(LIT, frozenset(c), decode(c), has_long=c in _LONG_TO_SHORT))
            i = j
            continue
        i += 1
    while toks and toks[0].kind == SEP:
        toks.pop(0)
    while toks and toks[-1].kind == SEP:
        toks.pop()
    return toks


def _rx_class(chars: frozenset[str]) -> str:
    if len(chars) == 1:
        return re.escape(next(iter(chars)))
    return "[" + "".join(re.escape(c) for c in sorted(chars)) + "]"


_X_LETTER = _rx_class(ALL_CODES)


def _segments(toks: list[Tok]) -> tuple[list[list[Tok]], int]:
    segs: list[list[Tok]] = [[]]
    for t in toks:
        if t.kind in (STAR, ANY):
            segs.append([])
        else:
            segs[-1].append(t)
    return segs, len(segs) - 1


def _glob_regex(segs: list[list[Tok]], x: str) -> str:
    def seg(ts: list[Tok]) -> str:
        return "".join(_rx_class(t.chars) for t in ts)

    if len(segs) == 1:
        return seg(segs[0])
    # Atomic groups (Python >= 3.11) keep masks like '*а*а*а*а*а*а*а*б' linear:
    # without them a failing match backtracks exponentially (ReDoS).
    mid = "".join(f"(?>{x}*?{seg(s)})" for s in segs[1:-1])
    return seg(segs[0]) + mid + f"{x}*" + seg(segs[-1])


@dataclass
class Mask:
    """Compiled linguistic pattern mask over PUA-encoded Ingush words.

    Syntax: ``?`` single letter, ``*`` 0+ letters within a word, ``**`` across
    spaces/hyphens, ``<`` vowel, ``>`` consonant, ``[рл]`` / ``[^аи]`` letter set.
    """

    source: str
    tokens: list[Tok]
    length: bool = False
    regex: re.Pattern[str] = field(init=False, repr=False)
    exact: bool = field(init=False)
    stars: int = field(init=False)

    def __post_init__(self) -> None:
        toks = self.tokens
        self.stars = sum(1 for t in toks if t.kind in (STAR, ANY))
        has_any = any(t.kind == ANY for t in toks)
        if not has_any:
            words: list[list[Tok]] = [[]]
            seps: list[str] = []
            for t in toks:
                if t.kind == SEP:
                    seps.append(next(iter(t.chars)))
                    words.append([])
                else:
                    words[-1].append(t)
            body = ""
            for k, w in enumerate(words):
                body += _glob_regex(_segments(w)[0], _X_LETTER)
                if k < len(seps):
                    body += re.escape(seps[k])
            self.exact = True
        else:
            body = _glob_regex(_segments(toks)[0], r"[^\n]")
            self.exact = False
        self.regex = re.compile("^" + body + "$", re.M)

    def match(self, key: str) -> bool:
        """Test an encoded PUA ``key`` against the mask (``None`` behaves like ``""``)."""
        key = as_text(key)
        if not self.regex.fullmatch(key):
            return False
        if self.exact or not (" " in key or "-" in key):
            return True
        return _dp_match(self.tokens, key)

    def match_word(self, text: str) -> bool:
        """Encode ``text`` and test it against the mask."""
        return self.match(encode(text, keep_length=self.length))

    @property
    def text(self) -> str:
        return "".join(t.text for t in self.tokens)

    @property
    def fixed_len(self) -> int | None:
        return None if self.stars else sum(1 for t in self.tokens if t.kind in (LIT, CLS))

    @property
    def needs_long(self) -> bool:
        return any(
            t.has_long or (t.kind == LIT and next(iter(t.chars)) in _LONG_TO_SHORT)
            for t in self.tokens
        )

    @property
    def min_len(self) -> int:
        return sum(1 for t in self.tokens if t.kind in (LIT, CLS))

    def literal_suffix(self) -> str:
        out: list[str] = []
        for t in reversed(self.tokens):
            if t.kind != LIT:
                break
            out.append(next(iter(t.chars)))
        return "".join(reversed(out))

    def literal_prefix(self) -> str:
        out: list[str] = []
        for t in self.tokens:
            if t.kind != LIT:
                break
            out.append(next(iter(t.chars)))
        return "".join(out)

    def glob(self, *, reverse: bool = False) -> str:
        parts: list[str] = []
        for t in reversed(self.tokens) if reverse else self.tokens:
            if t.kind in (STAR, ANY):
                if not parts or parts[-1] != "*":
                    parts.append("*")
            elif t.kind == CLS:
                parts.append("[" + "".join(sorted(t.chars)) + "]")
            else:
                parts.append(next(iter(t.chars)))
        return "".join(parts)


def _dp_match(toks: list[Tok], s: str) -> bool:
    n = len(s)
    cur = [False] * (n + 1)
    cur[0] = True
    for t in toks:
        nxt = [False] * (n + 1)
        if t.kind in (STAR, ANY):
            for j in range(n + 1):
                if cur[j] or (j and nxt[j - 1] and (t.kind == ANY or s[j - 1] not in SEPARATORS)):
                    nxt[j] = True
        else:
            for j in range(1, n + 1):
                if cur[j - 1] and s[j - 1] in t.chars:
                    nxt[j] = True
        cur = nxt
        if not any(cur):
            return False
    return cur[n]


def compile_mask(mask: str, *, length: bool = False) -> Mask:
    """Compile an Ingush pattern mask (``? * ** < > [...]``) into a :class:`Mask`.

    The mask length is not limited here. Matching a mask with ``**`` against a
    phrase costs O(len(mask) x len(key)); a service that takes masks from users
    should cap their length (PaydaDosh accepts at most 40 characters).
    """
    mask = as_text(mask)
    toks = _tokenize_mask(mask or "", length)
    if not toks:
        raise MaskError("Маска пустая.", "Любое слово — «*», любое сочетание — «**».")
    return Mask(source=mask, tokens=toks, length=length)


__all__ = [
    "LETTERS_RULE",
    "ALPHABET",
    "DIGRAPHS",
    "VOWELS",
    "CONSONANTS",
    "SIGNS",
    "fold",
    "letters",
    "encode",
    "decode",
    "strip_length",
    "n_letters",
    "syllables",
    "last_letter_class",
    "sort_key",
    "rev_key",
    "Mask",
    "MaskError",
    "compile_mask",
]
