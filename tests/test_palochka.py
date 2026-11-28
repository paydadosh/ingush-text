"""Tests for ingush_text.palochka (display/index normalization and OCR repair)."""
import time
from pathlib import Path

import pytest

from ingush_text import (
    PALOCHKA,
    PALOCHKA_LOWER,
    fix_palochka,
    fix_palochka_text,
    load_wordlist,
    normalize_palochka_display,
    normalize_palochka_index,
    wordlist_key,
)


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("шоллагIа", "шоллагӀа"),
        ("г1улакхаш", "гӀулакхаш"),
        ("гiалгiай", "гӀалгӀай"),
        ("гlалгlай", "гӀалгӀай"),
        ("гІалгІай", "гӀалгӀай"),
        ("гӏалгӏай", "гӀалгӀай"),
        ("ГLАЛГLАЙ", "ГӀАЛГӀАЙ"),
        # Latin L only between uppercase Cyrillic letters
        ("Lондон", "Lондон"),
        ("КLасс", "КLасс"),
        ("тIIирг", "тӀӀирг"),
        ("теIIа", "теӀӀа"),
        ("Iовдал", "Ӏовдал"),
        ("1уйре", "Ӏуйре"),
        ("ЦIи", "ЦӀи"),
        ("1941 шу", "1941 шу"),
        ("12 г1ала, 100 сом", "12 гӀала, 100 сом"),
        ("Jack London 1941", "Jack London 1941"),
        ("Корта VIIIКХАЙКАНЗА", "Корта VIIIКХАЙКАНЗА"),
        # Roman numerals glued to a heading: a run of 2+ twins before Cyrillic stays
        ("Корта IIНИКЪ ХЬЕХАР", "Корта IIНИКЪ ХЬЕХАР"),
        ("Корта IIIЧӀОАГӀАЛЕ", "Корта IIIЧӀОАГӀАЛЕ"),
        ("Глава IIВОЖАТЫЙ", "Глава IIВОЖАТЫЙ"),
        # ...while a run after Cyrillic is a double palochka (тӀӀийрг, тоӀӀадаь)
        ("тIатеIIа", "тӀатеӀӀа"),
        ("тIIийрг", "тӀӀийрг"),
        ("вахар||а", "вахар||а"),
        ("IV век", "IV век"),
        ("10а", "10а"),
        ("а12", "а12"),
        ("", ""),
    ],
)
def test_normalize_palochka_display(raw, expected):
    assert normalize_palochka_display(raw) == expected


def test_normalize_palochka_index():
    assert normalize_palochka_index("ГӀалгӀай") == "Гӏалгӏай"
    assert normalize_palochka_index("г1алг1ай") == "гӏалгӏай"
    assert normalize_palochka_index("hello") == "hello"
    assert normalize_palochka_index("г|алг|ай") == "гӏалгӏай"
    # Document-wide gate affects digits when Cyrillic is present (index-only behavior)
    assert normalize_palochka_index("1941 шу") == "ӏ94ӏ шу"


def test_fix_palochka_ocr_medial_and_initial():
    text, fixes = fix_palochka("Iовдал г1ала гIалгIай ц!и ГLАЛГLАЙ тIIирг теIIа")
    assert text == "Ӏовдал гӀала гӀалгӀай цӀи ГӀАЛГӀАЙ тӀӀирг теӀӀа"
    assert len(fixes) == 7
    assert all(f["known"] is False for f in fixes)


def test_fix_palochka_protects_punctuation_and_numbers():
    assert fix_palochka_text("1941г VIIIКХАЙКАНЗА") == "1941г VIIIКХАЙКАНЗА"
    assert fix_palochka_text("вахар||а") == "вахар||а"
    assert fix_palochka_text("||овдал") == "||овдал"
    assert fix_palochka_text("Дика!!") == "Дика!!"
    assert fix_palochka_text("вахар|ДӀадаьккхар") == "вахар|ДӀадаьккхар"
    assert fix_palochka_text("Дика!Хьо") == "Дика!Хьо"
    assert fix_palochka_text("Хьо!Дика!") == "Хьо!Дика!"
    assert fix_palochka_text("Jack London 1941") == "Jack London 1941"
    assert fix_palochka_text("Корта IIНИКЪ") == "Корта IIНИКЪ"


@pytest.mark.parametrize(
    "raw",
    [
        # '|' / '!' opening a token is never repaired (as on PaydaDosh): before a
        # consonant it would make a non-word, before a vowel it may be punctuation.
        "ер |сога",
        "хьо |ва",
        "аз |хьо",
        "!хьо",
        "|хӀама",
        "|ХӀАМА",
        "(|ТӀА)",
        "|овдал",
        "аз |овдал",
        "(|АЬРЖА)",
        "кхеталуш,|Хьо",
        "Ӏа!..|сога",
    ],
)
def test_fix_palochka_keeps_token_initial_pipe_and_bang(raw):
    text, fixes = fix_palochka(raw)
    assert text == raw
    assert fixes == []


def test_fix_palochka_latin_l_only_in_all_caps():
    assert fix_palochka_text("ГLАЛГLАЙ") == "ГӀАЛГӀАЙ"
    assert fix_palochka_text("Lондон") == "Lондон"
    assert fix_palochka_text("КLасс") == "КLасс"


def test_fix_palochka_mixed_palochka_and_invalid_known():
    text, fixes = fix_palochka("гӏалгIай")
    assert text == "гӀалгӀай"
    assert fixes == [{"from": "гӏалгIай", "to": "гӀалгӀай", "known": False}]
    with pytest.raises(TypeError):
        fix_palochka("т1ехьаг1", known="тӀехьагӀ")  # type: ignore[arg-type]
    assert normalize_palochka_display(None) == ""  # type: ignore[arg-type]
    assert normalize_palochka_index(None) == ""  # type: ignore[arg-type]


def test_fix_palochka_word_final_requires_known():
    # Without wordlist: trailing 1/I is NOT touched (could be a footnote)
    assert fix_palochka_text("т1ехьаг1") == "тӀехьаг1"
    # With collection known: word-final palochka IS repaired
    text, fixes = fix_palochka("т1ехьаг1 кхы1", known={"тӀехьагӀ"})
    assert text == "тӀехьагӀ кхы1"
    assert fixes == [{"from": "т1ехьаг1", "to": "тӀехьагӀ", "known": True}]
    # With callable predicate
    text2, _ = fix_palochka("дегI", known=lambda w: wordlist_key(w) == "дегӏ")
    assert text2 == "дегӀ"


def test_wordlist_key_and_load_wordlist(tmp_path: Path):
    assert wordlist_key("Да́ха") == "даха"
    assert wordlist_key("ГӀалгӀай") == "гӏалгӏай"
    assert wordlist_key("Актёр") == "актёр"

    dic = tmp_path / "sample.dic"
    dic.write_text("2\n# comment\nтӀехьагӀ/A\nдегӀ\n\n", encoding="utf-8")
    loaded = load_wordlist(dic)
    assert loaded == frozenset({"тӏехьагӏ", "дегӏ"})
    assert fix_palochka_text("т1ехьаг1 дег1", known=loaded) == "тӀехьагӀ дегӀ"
    assert PALOCHKA == "\u04c0"
    assert PALOCHKA_LOWER == "\u04cf"


def test_load_wordlist_none_and_missing(tmp_path: Path):
    assert load_wordlist() is None
    assert load_wordlist(None) is None
    assert load_wordlist("") is None
    assert load_wordlist(tmp_path / "missing.dic") is None
    # None is accepted as `known`: word-final palochka is then left alone
    assert fix_palochka_text("т1ехьаг1", known=load_wordlist()) == "тӀехьаг1"


def test_fix_palochka_long_lookalike_run_is_linear():
    # Each lookalike of a run used to rescan the rest of the run (quadratic: 240 s here).
    for ch in "Il":
        s = "а" + ch * 100_000 + "б"
        t = time.perf_counter()
        out = fix_palochka_text(s)
        assert time.perf_counter() - t < 1.0
        assert out == "а" + PALOCHKA * 100_000 + "б"
    # A run that does not reach a Cyrillic letter is still left alone.
    assert fix_palochka_text("а" + "I" * 50_000) == "а" + "I" * 50_000
    assert fix_palochka_text("теIIа тIIирг теII") == "теӀӀа тӀӀирг теII"


def _synthetic_words(n):
    # Not Ingush words: distinct keys for timing only.
    return [f"w{i:06d}" for i in range(n)]


def test_fix_palochka_big_wordlist_is_not_rekeyed_per_call(tmp_path: Path):
    words = _synthetic_words(200_000)
    dic = tmp_path / "big.dic"
    dic.write_text("\n".join(words + ["тӀехьагӀ", "дегӀ"]) + "\n", encoding="utf-8")
    loaded = load_wordlist(dic)
    plain = frozenset(words + ["ТӀехьагӀ", "ДегӀ"])  # not keys yet: normalized once, then cached
    for known in (loaded, plain):
        assert fix_palochka_text("т1ехьаг1 дег1", known=known) == "тӀехьагӀ дегӀ"
        t = time.perf_counter()
        for _ in range(200):
            fix_palochka("т1ехьаг1 мотт", known=known)
        assert time.perf_counter() - t < 0.5, type(known)


def test_fix_palochka_known_collections_are_not_mixed_up():
    a, b = frozenset({"дегӀ"}), frozenset({"тӀехьагӀ"})
    assert fix_palochka_text("дег1 т1ехьаг1", known=a) == "дегӀ тӀехьаг1"
    assert fix_palochka_text("дег1 т1ехьаг1", known=b) == "дег1 тӀехьагӀ"
    # A mutable collection is read on every call, so a change is seen.
    s = {"дегӀ"}
    assert fix_palochka_text("т1ехьаг1", known=s) == "тӀехьаг1"
    s.add("тӀехьагӀ")
    assert fix_palochka_text("т1ехьаг1", known=s) == "тӀехьагӀ"
    # Set operations on the load_wordlist() result give a plain frozenset (re-keyed).
    extra = frozenset({"дегӀ"}) | {"ТӀехьагӀ"}
    assert fix_palochka_text("т1ехьаг1", known=extra) == "тӀехьагӀ"
