"""ingush-text: zero-dependency text processing for Ingush (inh).

Extracted from PaydaDosh (https://paydadosh.ru).

Input contract (all text functions): ``str`` or ``None``; ``None`` behaves like
``""`` and yields the empty result of the function (``""``, ``[]``,
``frozenset()``, ``0`` or ``False``); ``bytes`` and other types raise
:class:`TypeError`.
"""
from __future__ import annotations

from .alphabet import (
    ALPHABET,
    CONSONANTS,
    DIGRAPHS,
    LETTERS_RULE,
    SIGNS,
    VOWELS,
    Mask,
    MaskError,
    compile_mask,
    decode,
    encode,
    fold,
    last_letter_class,
    letters,
    n_letters,
    rev_key,
    sort_key,
    strip_length,
    syllables,
)
from .latin1930 import latin1930_to_cyrillic
from .normalize import (
    clean_for_display,
    clean_text,
    fold_latin_homoglyphs,
    fold_ocr_lookalikes,
    is_latin_heavy,
    norm_space,
    normalize_definition_safe,
    normalize_for_index,
    normalize_for_search,
    strip_accents_latin_only,
    strip_stress,
)
from .numbers import (
    CLASS_LETTERS,
    MAX_NUMBER,
    cardinal,
    class_forms,
    class_note,
    class_variable,
    number_to_words,
    ordinal,
)
from .palochka import (
    PALOCHKA,
    PALOCHKA_LOWER,
    fix_palochka,
    fix_palochka_text,
    load_wordlist,
    normalize_palochka_display,
    normalize_palochka_index,
    wordlist_key,
)
from .tokenizer import (
    WORD_MARKS,
    length_marks,
    length_signature,
    tokenize,
)
from .translit import (
    DEFAULT_SCHEME,
    RULES,
    SCHEMES,
    clean_for_translit,
    palochka_unsure,
    transliterate,
    transliterate_all,
)

__version__ = "0.1.0"

__all__ = [
    "__version__",
    # palochka
    "PALOCHKA",
    "PALOCHKA_LOWER",
    "normalize_palochka_display",
    "normalize_palochka_index",
    "fix_palochka",
    "fix_palochka_text",
    "wordlist_key",
    "load_wordlist",
    # normalize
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
    # tokenize
    "WORD_MARKS",
    "tokenize",
    "length_marks",
    "length_signature",
    # letters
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
    # translit
    "SCHEMES",
    "DEFAULT_SCHEME",
    "RULES",
    "clean_for_translit",
    "transliterate",
    "transliterate_all",
    "palochka_unsure",
    # latin1930
    "latin1930_to_cyrillic",
    # numbers
    "MAX_NUMBER",
    "CLASS_LETTERS",
    "cardinal",
    "ordinal",
    "class_forms",
    "class_variable",
    "class_note",
    "number_to_words",
]
