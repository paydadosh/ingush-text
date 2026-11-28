"""Public API surface and the common None/bytes input contract."""
import re
from pathlib import Path

import pytest

import ingush_text as it

README = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")


def test_all_names_exist_and_are_documented():
    for name in it.__all__:
        assert hasattr(it, name), name
        if name != "__version__":
            assert f"`{name}`" in README, f"{name} is exported but not documented in README"


@pytest.mark.parametrize(
    "name",
    [
        "PAL", "PAL_DISPLAY", "PALOCHKA_DISPLAY",          # ambiguous code points
        "normalize_palochka", "normalize_ingush_palochka",  # aliases
        "query_tokens", "fts_tokens", "translit_1930", "convert_latin1930_word",
        "COLLECTIVE", "CLASS_FORMS",                        # mutable tables
        "normalize_separators", "remove_double_pipes", "drop_latin_if_cyrillic_present",
    ],
)
def test_not_exported(name):
    assert name not in it.__all__
    assert not hasattr(it, name)


def test_submodule_all_has_no_ambiguous_palochka():
    from ingush_text import alphabet, latin1930, numbers, palochka, tokenizer, translit

    for mod in (alphabet, latin1930, numbers, palochka, tokenizer, translit):
        for name in mod.__all__:
            assert hasattr(mod, name), (mod.__name__, name)
            assert not re.fullmatch(r"PAL(_DISPLAY)?", name), (mod.__name__, name)
    assert it.PALOCHKA == "\u04c0"
    assert it.PALOCHKA_LOWER == "\u04cf"


STR_FUNCS = [
    it.normalize_palochka_display, it.normalize_palochka_index, it.wordlist_key,
    it.fix_palochka_text, it.norm_space, it.strip_stress, it.strip_accents_latin_only,
    it.fold_latin_homoglyphs, it.fold_ocr_lookalikes, it.normalize_for_search,
    it.normalize_for_index, it.normalize_definition_safe, it.clean_for_display,
    it.clean_text, it.fold, it.encode, it.decode, it.strip_length, it.sort_key,
    it.rev_key, it.last_letter_class, it.clean_for_translit, it.transliterate,
    it.latin1930_to_cyrillic,
]
OTHER_FUNCS = [
    (it.fix_palochka, ("", [])),
    (it.tokenize, []),
    (it.letters, []),
    (it.length_marks, frozenset()),
    (it.length_signature, ("", ())),
    (it.n_letters, 0),
    (it.syllables, 0),
    (it.is_latin_heavy, False),
    (it.palochka_unsure, []),
    (it.transliterate_all, {"1934": "", "ascii": ""}),
]


@pytest.mark.parametrize("fn", STR_FUNCS, ids=lambda f: f.__name__)
def test_none_is_empty_and_bytes_raise(fn):
    assert fn(None) == ""
    assert fn("") == ""
    with pytest.raises(TypeError):
        fn(b"\xd0\xb0")
    with pytest.raises(TypeError):
        fn(b"")


@pytest.mark.parametrize("fn,empty", OTHER_FUNCS, ids=lambda x: getattr(x, "__name__", ""))
def test_none_gives_empty_result_and_bytes_raise(fn, empty):
    assert fn(None) == empty
    assert fn("") == empty
    with pytest.raises(TypeError):
        fn(b"\xd0\xb0")


def test_compile_mask_none_and_bytes():
    with pytest.raises(it.MaskError):
        it.compile_mask(None)  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        it.compile_mask(b"*")  # type: ignore[arg-type]
