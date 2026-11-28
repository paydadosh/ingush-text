"""Tests for ingush_text.translit (Cyrillic -> Latin 1934 and ASCII schemes)."""
import json
import time
from pathlib import Path

import pytest

from ingush_text import (
    ALPHABET,
    RULES,
    SCHEMES,
    letters,
    normalize_palochka_display,
    palochka_unsure,
    transliterate,
    transliterate_all,
)
from ingush_text import translit as T

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "ingush_latin_cases.json"
DATA = json.loads(FIXTURE.read_text(encoding="utf-8"))


def test_fixture_cases():
    assert DATA["rules"] == RULES
    for case in DATA["cases"]:
        for scheme in SCHEMES:
            assert transliterate(case["in"], scheme) == case[scheme], (scheme, case["in"])


def test_transliterate_all_and_invalid_scheme():
    both = transliterate_all("Аьттув хилба шун!")
    assert both == {"1934": "Ättuv xilba šun!", "ascii": "Eattuv xilba shun!"}
    with pytest.raises(ValueError):
        transliterate("гӀала", "unknown")


@pytest.mark.parametrize("unit", ALPHABET)
def test_every_alphabet_letter(unit):
    d = T.data()
    shown = unit.replace("\u04cf", "\u04c0")
    for scheme in SCHEMES:
        v = d["schemes"][scheme]["letters"][unit]
        iot = v.get("iot") or v["lat"]
        alone = T._title(iot) if unit == "\u04cf" else iot
        assert transliterate(shown, scheme) == alone
        assert transliterate("а " + shown, scheme) == "a " + iot
        assert transliterate("м" + shown + "м", scheme) == "m" + v["lat"] + "m"
        assert transliterate((shown + "мам").upper(), scheme) == (iot + "mam").upper()


@pytest.mark.parametrize(
    "word",
    ["гӀалгӀай", "лакхье", "аьшкхьакха", "даккха", "лерттӀа", "гӀуракхъенна", "харцхӀама", "тӀӀирг"],
)
def test_tokenizer_agrees_with_letters(word):
    assert [tok[0] for tok in T.tokenize_letters(T.clean_for_translit(word))] == letters(word)


def test_palochka_unsure():
    text = "Ӏуйре дика йойла! Ассалам Ӏалайкум, дӀа. «Ӏа» ала\nӀа"
    assert palochka_unsure(text) == ["Ӏалайкум"]
    assert palochka_unsure("ер Ӏа ер Ӏа ер ӀА") == ["Ӏа"]
    assert palochka_unsure("ер Ӏа", limit=0) == []


def test_data_returns_fresh_copy_and_double_lookalike():
    d = T.data()
    d["rules"] = "mutated"
    assert T.data()["rules"] == RULES
    assert transliterate("теIIа", "1934") == transliterate("теӀӀа", "1934")
    assert T.fold_homoglyphs(None) == ""  # type: ignore[arg-type]
    assert T.fold_palochka(None) == ""  # type: ignore[arg-type]
    assert T.tokenize_letters(None) == []  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "sample",
    [
        "кIант", "Iаьржа", "1941 шу", "Jack London 1941", "т1ера",
        "шоллагIа", "Корта VIIIКХАЙКАНЗА", "1уйре", "10а", "а12", "IV век",
    ],
)
def test_fold_palochka_matches_display(sample):
    assert T.fold_palochka(sample).replace("\u04cf", "\u04c0") == normalize_palochka_display(sample)


def _synthetic_palochka_words(n):
    # Not Ingush words: distinct Ӏ-initial strings for counting and timing only.
    letters = "абвгдз"
    out = []
    for i in range(n):
        w = ""
        while True:
            i, r = divmod(i, len(letters))
            w += letters[r]
            if not i:
                break
        out.append("Ӏ" + w)
    return out


def test_palochka_unsure_limit_none_and_big_limit():
    words = _synthetic_palochka_words(20_000)
    text = "ер " + " ".join(words)
    t = time.perf_counter()
    assert palochka_unsure(text, limit=10**9) == words
    assert time.perf_counter() - t < 1.0
    assert palochka_unsure(text, limit=None) == words
    assert palochka_unsure(text, limit=3) == words[:3]
    assert palochka_unsure("ер Ӏа ер Ӏа", limit=None) == ["Ӏа"]
