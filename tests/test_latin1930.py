"""Tests for ingush_text.latin1930 (1929-1938 Ingush Latin -> Cyrillic)."""
import pytest

from ingush_text import PALOCHKA, latin1930_to_cyrillic
from ingush_text.latin1930 import convert_word


def test_title_and_sentence():
    assert latin1930_to_cyrillic("ꜦAŽA-MURD") == "ХЬАЖА-МУРД"
    assert latin1930_to_cyrillic("Ꜧaža-Murd") == "Хьажа-Мурд"
    assert latin1930_to_cyrillic("(Ꜧalxara ujla).") == "(Хьалхара уйла)."
    assert latin1930_to_cyrillic("So juqhe gholla chavoaghar.") == "Со юкъе гӀолла цӀавоагӀар."
    assert latin1930_to_cyrillic("čhoagha") == "чӀоагӀа"
    assert convert_word("Yad") == "Ӏад"


@pytest.mark.parametrize(
    "lat,cyr",
    [
        ("hama", "хӀама"),
        ("vorh", "ворхӀ"),
        ("ꜧalxara", "хьалхара"),
        ("täraꜧ", "таьрахь"),
        ("yärža", "Ӏаьржа"),
        ("voy", "воӀ"),
        ("čhoagha", "чӀоагӀа"),
        ("qoq", "кхокх"),
        ("jäqqa", "яьккха"),
        ("juqqhe", "юккъе"),
        ("bhä", "бӀаь"),
        ("dha", "дӀа"),
        # ü -> уь (Tsokiev 1935): modern spelling has no уь, so a letter, not a word.
        ("ü", "уь"),
        ("jar", "яр"),
        ("ješ", "еш"),
        ("nijsjenna", "нийсъенна"),
        ("jettargja", "еттаргья"),
        ("ersi", "эрси"),
        ("ekvator", "экватор"),
        ("cꜧa’", "цхьаъ"),
        ("pxi'", "пхиъ"),
        ("m’ yärža", "м’ " + PALOCHKA + "аьржа"),
        # вӀаьштӀехьа: 19 sentences of the corpus (Хьажа-Мурд); the acute is a long vowel.
        ("vhäštheꜧá", "вӀаьштӀехьа́"),
        ("NOXČ-GHALGHAJ ABAT", "НОХЧ-ГӀАЛГӀАЙ АБАТ"),
        ("yo", "Ӏо"),
    ],
)
def test_historical_words(lat, cyr):
    assert latin1930_to_cyrillic(lat) == cyr


def test_non_latin_untouched():
    src = "=== с. 2 ===\nПеревод Мальсагова О.\nСердало—1931—Krajnacizdat.\n"
    assert latin1930_to_cyrillic(src) == "=== с. 2 ===\nПеревод Мальсагова О.\nСердало—1931—Крайнациздат.\n"


def test_edge_cases():
    # Case-expanding Unicode letter 'İ' (U+0130) must not raise IndexError
    assert latin1930_to_cyrillic("İstanbul").startswith("И")
    # Paired single quotes around a vowel-final word must not turn closing quote into 'ъ'
    assert latin1930_to_cyrillic("'ghala'") == "'гӀала'"
    # Long iotated vowel 'já' -> 'я́'
    assert latin1930_to_cyrillic("jáqqa") == "я́ккха"
    # Explicit empty units dict respected cleanly
    assert convert_word("gh", units={}) == "gh"
    assert convert_word(None) == ""  # type: ignore[arg-type]
