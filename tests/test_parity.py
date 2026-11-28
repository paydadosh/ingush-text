"""Parity with the PaydaDosh site code on real dictionary and corpus strings.

The reference pairs are **not distributed** (not in the sdist, not in the public
repository): they are fragments of dictionary definitions and corpus texts whose
authors have not agreed to an open license. The test runs only where
``tests/data/parity_<function>.jsonl`` is present and is skipped otherwise.

Each file holds ``{"src", "in", "out"}`` lines: ``in`` is a real string (or a
<=120-character window of one) from the PaydaDosh database, ``out`` is what the
PaydaDosh function returns for it:

=================================== =================================================
file                                PaydaDosh function
=================================== =================================================
parity_normalize_for_index          app/normalize.py normalize_for_index
parity_normalize_for_search         app/normalize.py normalize_for_search
parity_normalize_for_search_keep_.. app/normalize.py normalize_for_search(drop_pipes=False)
parity_normalize_palochka_display   app/normalize.py normalize_palochka_display
parity_clean_text                   tools/ml_ingush/textnorm.py clean
parity_fix_palochka                 app/services/text_ocr.py fix_palochka (known=None)
=================================== =================================================

Every row must match exactly, except the deliberate differences listed in
``tests/data/parity_divergences.jsonl`` (``{"func", "in", "out", "reason"}``: what
this package returns and the class of the difference, explained in ``REASONS``).
"""
import json
from pathlib import Path

import pytest

import ingush_text as it

DATA = Path(__file__).resolve().parent / "data"

FUNCS = {
    "normalize_for_index": it.normalize_for_index,
    "normalize_for_search": it.normalize_for_search,
    "normalize_for_search_keep_pipes": lambda s: it.normalize_for_search(s, drop_pipes=False),
    "normalize_palochka_display": it.normalize_palochka_display,
    "clean_text": it.clean_text,
    "fix_palochka": it.fix_palochka_text,
}

# Classes of deliberate differences (the strings themselves are in the private data).
REASONS = {
    "CYR_ROMAN_RUN": (
        "Roman numeral typed with Cyrillic Х ('ХХХII', 'ХII-ча'): a run of lookalikes after Cyrillic becomes "
        "a double palochka here (needed for тӀӀийрг, теӀӀа); PaydaDosh converts only the first one ('ХӀI'). "
        "Neither is right for a numeral; it cannot be told apart from a word."
    ),
    "CIRCUMFLEX": (
        "clean_text also strips the circumflex U+0302 (length notation 'Ва̂ха', French 'êtes'), as "
        "strip_stress in app/normalize.py does; tools/ml_ingush/textnorm.clean does not."
    ),
    "VERSE_BREAK": (
        "'|' / '!' between a lowercase and an uppercase letter is a verse break or a missing space "
        "('вахар|ДӀадаьккхар', 'Дика!Хьо') and is kept; PaydaDosh turns it into Ӏ."
    ),
}


def _load(path):
    with path.open(encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def _divergences():
    path = DATA / "parity_divergences.jsonl"
    if not path.exists():
        return {}
    return {(r["func"], r["in"]): (r["out"], r["reason"]) for r in _load(path)}


@pytest.mark.parametrize("name", sorted(FUNCS))
def test_parity_with_paydadosh(name):
    path = DATA / f"parity_{name}.jsonl"
    if not path.exists():
        pytest.skip(
            "reference pairs are private (not distributed); "
            "see https://github.com/paydadosh/ingush-text#parity-with-paydadosh"
        )
    fn = FUNCS[name]
    rows = _load(path)
    known = _divergences()
    assert len(rows) >= 1000
    unexpected, used = [], set()
    for row in rows:
        got = fn(row["in"])
        key = (name, row["in"])
        if key in known:
            expected, _reason = known[key]
            assert row["out"] != expected, f"listed divergence no longer differs: {row['in']!r}"
            assert got == expected, (row["in"], got)
            used.add(key)
        elif got != row["out"]:
            unexpected.append((row["in"], row["out"], got))
    assert not unexpected, f"{len(unexpected)} unexpected differences, first: {unexpected[:3]}"
    stale = {k for k in known if k[0] == name} - used
    assert not stale, f"divergences listed but not in the data: {sorted(stale)[:3]}"


def test_every_divergence_has_a_reason():
    for (func, _in), (_out, reason) in _divergences().items():
        assert func in FUNCS
        assert reason in REASONS
