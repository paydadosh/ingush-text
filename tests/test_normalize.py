"""Tests for ingush_text.normalize (stress, homoglyphs, search/index/display)."""
import unicodedata

import pytest

from ingush_text import (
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
from ingush_text.normalize import (
    drop_latin_if_cyrillic_present,
    normalize_separators,
    remove_double_pipes,
)


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("а́га", "ага"),
        ("ага́", "ага"),
        ("да́ха", "даха"),
        ("ха̌р", "хар"),
        ("мӑрха", "марха"),
        ("ӓга", "ага"),
        ("Ва̂ха̂", "Ваха"),
        ("до̄ха", "доха"),
        ("гӀалгӀай", "гӀалгӀай"),  # preserves й and Ӏ
        ("актёр", "актёр"),        # preserves ё
        ("Актёраш", "Актёраш"),
        ("", ""),
    ],
)
def test_strip_stress_preserves_short_i_and_yo(raw, expected):
    assert strip_stress(raw) == expected
    assert strip_stress(unicodedata.normalize("NFD", raw)) == expected


def test_fold_latin_homoglyphs():
    assert fold_latin_homoglyphs("écap") == "есар"
    assert fold_latin_homoglyphs("e\u0301cap") == "есар"
    assert fold_latin_homoglyphs("IaIa") == "ӏаӏа"
    assert fold_latin_homoglyphs("hello") == "hello"
    assert fold_latin_homoglyphs("гӀалгӀай") == "гӀалгӀай"


def test_fold_ocr_lookalikes():
    assert fold_ocr_lookalikes("ҚӀеззига") == "КӀеззига"
    assert fold_ocr_lookalikes("теIIа бола саг kxokx") == "теӀӀа бола саг кхокх"
    assert fold_ocr_lookalikes("ёa") == "ёа"
    assert fold_ocr_lookalikes("Jack London") == "Jack London"


def test_normalize_for_search_and_index():
    assert normalize_for_index("ГIалгIай") == "гӏалгӏай"
    assert normalize_for_index("а́га") == "ага"
    assert normalize_for_index("вахар||а") == "вахара"
    assert normalize_for_index("актёр") == "актер"
    assert normalize_for_search("Да́ха (идти), 2026!") == "даха идти"
    # Document-wide 1->ӏ gate runs before digit stripping (exact paydadosh.ru index parity)
    assert normalize_for_search("Да́ха (идти), 1941!") == "даха идти ӏ ӏ"
    assert normalize_for_search("г1алг1ай-мотт") == "гӏалгӏай мотт"
    assert normalize_for_search("") == ""


def test_display_and_clean_helpers():
    assert norm_space("  гӀалгӀай   мотт \n ") == "гӀалгӀай мотт"
    assert normalize_separators("а—б–в") == "а-б-в"
    assert remove_double_pipes("а́йпе|| саг") == "а́йпе саг"
    assert clean_for_display("  ГӀалгӀай — мотт|| ") == "ГӀалгӀай - мотт"
    assert clean_for_display("Jack London — 1941 шу") == "Jack London - 1941 шу"
    assert clean_text("  да́ха  г1ала \r\n 1941  ") == "даха гӀала 1941"
    assert normalize_definition_safe("Стол; Учёт; ГӀала") == "стол; учет; гӏала"
    assert strip_accents_latin_only("éé гӀалгӀай") == "ee гӀалгӀай"
    assert strip_accents_latin_only("e\u0301 q\u0301 да\u0301ха") == "e q да\u0301ха"
    assert drop_latin_if_cyrillic_present("abc гӀала") == "гӀала"
    assert is_latin_heavy("hello") is True
    assert is_latin_heavy("hello гӀала") is False
    assert is_latin_heavy("") is False
    for fn in (norm_space, normalize_separators, remove_double_pipes, strip_accents_latin_only, strip_stress, fold_latin_homoglyphs, fold_ocr_lookalikes):
        assert fn(None) == ""  # type: ignore[arg-type]
