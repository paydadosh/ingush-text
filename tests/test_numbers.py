"""Tests for ingush_text.numbers (vigesimal Ingush numerals)."""
import pytest

from ingush_text import (
    MAX_NUMBER,
    PALOCHKA_LOWER,
    cardinal,
    class_forms,
    class_note,
    class_variable,
    number_to_words,
    ordinal,
)


def test_cardinal_and_ordinal_display_palochka():
    assert isinstance(cardinal(0), str)  # site string for zero (not confirmed by print)
    assert ordinal(0) is None
    assert cardinal(1) == "цаӀ"
    assert ordinal(1) == "цхьоалагӀа"
    assert cardinal(2) == "шиъ"
    assert ordinal(2) == "шоллагӀа"
    assert cardinal(20) == "ткъо"
    assert cardinal(44) == "шовзткъе диъ"
    assert ordinal(44) == "шовзткъе диълагӀа"
    assert cardinal(100) == "цхьа бӀаь"
    assert ordinal(100) == "цхьа бӀоалагӀа"
    assert cardinal(2026) == "ши эзар ткъаь ялх"
    assert cardinal(MAX_NUMBER) is not None
    assert cardinal(MAX_NUMBER + 1) is None
    assert cardinal(-1) is None
    assert cardinal(True) is None


def test_palochka_lower_option():
    assert cardinal(1, palochka=PALOCHKA_LOWER) == "цаӏ"
    assert ordinal(2, palochka=PALOCHKA_LOWER) == "шоллагӏа"


def test_class_forms_and_notes():
    assert class_forms(4, "й") == {"collective": "йиъэ", "distributive": "йиъ-йиъ"}
    assert class_forms(14, "в") == {"collective": "вийтте"}
    assert class_forms(7, "в") == {}
    assert class_variable(14) == ["дийтта", "дийттлагӀа"]
    assert class_variable(84) == ["дезткъе", "диъ", "диълагӀа"]
    assert class_variable(400) == ["диъ"]
    assert class_variable(2026) == []
    assert "диъ, диълагӀа" in class_note(44)
    assert "не зависит" in class_note(2026)


def test_class_note_text_is_the_paydadosh_text():
    # Same wording as PaydaDosh numbers_inh.class_note (fed to LLM prompts):
    # the guard against inventing class letters must stay.
    assert class_note(44, palochka=PALOCHKA_LOWER) == (
        "Слова от «диъ» (4) и производных (дийтта 14, дезткъа 80) и составные с ними начинаются с классного "
        "показателя и меняются по классу существительного (справка страницы /numbers; в корпусе — «вийтта саг»). "
        "Здесь они в форме класса д: диъ, диълагӏа. Форм классов в, й, б для них здесь нет — не подставляй "
        "букву сам, проверь по словарю или корпусу."
    )
    assert class_note(2026) == (
        "В этом числе нет слов от «диъ» (4), «дийтта» (14), «дезткъа» (80) — по справке страницы /numbers только "
        "они меняются по классам; остальное от класса не зависит."
    )


def test_number_to_words_structured():
    res = number_to_words("44")
    assert res["found"] is True
    assert res["cardinal"] == "шовзткъе диъ"
    assert res["ordinal"] == "шовзткъе диълагӀа"
    assert res["class_variable"] == ["диъ", "диълагӀа"]

    res4 = number_to_words(4, cls="й")
    assert res4["collective"] == "диъэ"
    assert res4["class_forms"] == {"collective": "йиъэ", "distributive": "йиъ-йиъ"}

    assert number_to_words("abc")["error"] == "digits_only"
    assert number_to_words(None) == {"n": "", "found": False, "error": "digits_only"}  # type: ignore[arg-type]
    assert number_to_words("²")["error"] == "digits_only"
    assert number_to_words("9" * 5000)["error"] == "too_large"
    assert number_to_words(str(MAX_NUMBER + 1))["error"] == "too_large"
    with pytest.raises(TypeError):
        number_to_words(b"44")  # type: ignore[arg-type]


def test_number_to_words_many_leading_zeros():
    # int() of 5001 digits would hit Python's 4300-digit limit (ValueError).
    out = number_to_words("0" * 5000 + "1")
    assert out["found"] is True
    assert out["cardinal"] == cardinal(1)
    assert out["n"] == "0" * 5000 + "1"
    assert number_to_words("0" * 5000)["cardinal"] == cardinal(0)
    assert number_to_words("0" * 5000 + "1" * 22)["error"] == "too_large"


@pytest.mark.parametrize("bad", [[4], 4.0, "4", True, None, (4,), {4: 4}])
def test_class_forms_non_int_is_empty(bad):
    assert cardinal(bad) is None
    assert class_forms(bad) == {}
    assert class_forms(bad, "д") == {}
