"""Tests for ingush_text.alphabet (46-letter alphabet, collation, syllables, masks)."""
import json
import time
from pathlib import Path

import pytest

from ingush_text import (
    ALPHABET,
    CONSONANTS,
    DIGRAPHS,
    LETTERS_RULE,
    SIGNS,
    VOWELS,
    MaskError,
    compile_mask,
    decode,
    encode,
    last_letter_class,
    letters,
    n_letters,
    rev_key,
    sort_key,
    strip_length,
    syllables,
)

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "ing_letters_cases.json"
DATA = json.loads(FIXTURE.read_text(encoding="utf-8"))


def test_alphabet_counts():
    assert LETTERS_RULE == DATA["letters_rule"]
    assert len(ALPHABET) == 46
    assert len(DIGRAPHS) == 12
    assert len(VOWELS) == 12
    assert len(CONSONANTS) == 32
    assert len(SIGNS) == 2


@pytest.mark.parametrize("case", DATA["words"], ids=lambda c: c["word"])
def test_fixture_words(case):
    w = case["word"]
    assert letters(w) == case["letters"]
    assert n_letters(encode(w)) == case["n"]
    assert syllables(w) == case["syl"]
    assert last_letter_class(w) == case["last"]


@pytest.mark.parametrize("case", DATA["length_letters"], ids=lambda c: c["word"])
def test_fixture_length_letters(case):
    assert letters(case["word"], keep_length=True) == case["letters"]
    enc = encode(case["word"], keep_length=True)
    assert strip_length(enc) == encode(case["word"])


def test_alphabetical_order_and_decode():
    expected = DATA["order"]
    assert sorted(reversed(expected), key=sort_key) == expected
    assert decode(encode("ГӀалгӀай")) == "гӀалгӀай"
    assert decode(encode("ГӀалгӀай"), display=False) == "гӏалгӏай"
    assert rev_key("ботт") == encode("ботт")[::-1]


def test_iotated_syllables():
    assert syllables("аят") == 2
    assert syllables("Лидия") == 3
    assert syllables("дие") == 1


@pytest.mark.parametrize("case", DATA["masks"], ids=lambda c: c["mask"])
def test_fixture_masks(case):
    m = compile_mask(case["mask"])
    for word in case["match"]:
        assert m.match_word(word), (case["mask"], word)
    for word in case["no"]:
        assert not m.match_word(word), (case["mask"], word)


@pytest.mark.parametrize("bad_mask", DATA["mask_errors"])
def test_fixture_mask_errors(bad_mask):
    with pytest.raises(MaskError):
        compile_mask(bad_mask)


def test_consonant_acute_and_bracket_needs_long():
    # Acute on a consonant must not produce an invalid consonant+acute token
    assert letters("к\u0301х", keep_length=True) == ["к", "х"]
    assert encode("к\u0301х", keep_length=True) == encode("к") + encode("х")
    # Mask.needs_long detects explicit long vowels inside [...] brackets
    assert compile_mask("[а́о́]*", length=True).needs_long is True
    assert compile_mask("[^а́]*", length=True).needs_long is True
    assert compile_mask("[ао]*", length=True).needs_long is False
    assert compile_mask("гӀ<м", length=True).needs_long is False


def test_mask_backtracking_is_linear():
    # ReDoS guard: without atomic groups this mask took 16 s on 60 letters
    m = compile_mask("*а" * 7 + "*б")
    word = "а" * 60
    t0 = time.perf_counter()
    assert m.match_word(word) is False
    assert m.match_word(word + "б") is True
    assert time.perf_counter() - t0 < 0.5


def test_mask_match_none_and_bytes():
    assert compile_mask("*").match(None) is True  # type: ignore[arg-type]
    assert compile_mask("?").match(None) is False  # type: ignore[arg-type]
    assert compile_mask("?").match_word(None) is False  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        compile_mask("*").match(b"")  # type: ignore[arg-type]
