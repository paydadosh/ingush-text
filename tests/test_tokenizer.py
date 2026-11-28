"""Tests for ingush_text.tokenizer (palochka-safe and acute-safe tokenization)."""
import types

import ingush_text
import ingush_text.alphabet
import ingush_text.latin1930
import ingush_text.normalize
import ingush_text.numbers
import ingush_text.palochka
import ingush_text.tokenizer
import ingush_text.translit
from ingush_text import (
    length_marks,
    length_signature,
    normalize_for_index,
    tokenize,
)
from ingush_text.tokenizer import _fts_tokens


def test_submodules_not_shadowed():
    for name in ("palochka", "normalize", "tokenizer", "alphabet", "translit", "latin1930", "numbers"):
        assert isinstance(getattr(ingush_text, name), types.ModuleType), name
    assert ingush_text.tokenizer.tokenize is tokenize
    assert ingush_text.alphabet.ALPHABET is ingush_text.ALPHABET


def test_tokenize_does_not_split_uppercase_palochka():
    # Historical incident: regex missing U+04C0 split "ЦӀи" into ["Ц", "и"]
    assert tokenize("ЦӀи") == ["ЦӀи"]
    assert tokenize("ГӀалгӀай мотт — цӀена мотт!") == ["ГӀалгӀай", "мотт", "цӀена", "мотт"]
    assert tokenize("ЦӀи гӀалгӀай") == ["ЦӀи", "гӀалгӀай"]


def test_tokenize_keeps_combining_marks_and_latin_accents_attached():
    assert tokenize("да́ха", keep_marks=True) == ["да́ха"]
    assert tokenize("да́ха", keep_marks=False) == ["даха"]
    # Latin á inside Cyrillic word must not split the word
    assert tokenize("къайладáха", keep_marks=True) == ["къайладáха"]
    # Standalone combining mark is ignored
    assert tokenize(" \u0301 гӀала") == ["гӀала"]


def test_fts_tokens_is_internal_and_needs_normalized_input():
    # Not public: on raw text the class (no uppercase Ӏ) splits 'ЦӀи' (known trap)
    assert "fts_tokens" not in ingush_text.__all__
    assert not hasattr(ingush_text, "fts_tokens")
    assert not hasattr(ingush_text.tokenizer, "fts_tokens")
    norm = normalize_for_index("ЦӀи гӀалгӀай 1941")
    assert _fts_tokens(norm) == ["цӏи", "гӏалгӏай", "ӏ94ӏ"]


def test_length_marks_and_signature():
    assert length_marks("да́ха") == frozenset({1})
    assert length_marks("деша́") == frozenset({3})
    assert length_marks("даха") == frozenset()
    assert length_marks("гӀалгӀай") == frozenset()
    assert length_marks("а́йпе||") == frozenset({0})
    assert length_signature("лакхе да́ха") == ("лакхе даха", (frozenset(), frozenset({1})))
    # Standalone '||' separator does not emit a phantom token
    assert tokenize("слово || перевод") == ["слово", "перевод"]
    assert length_signature("слово || перевод") == ("слово перевод", (frozenset(), frozenset()))
