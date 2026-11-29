# Changelog

All notable changes to `ingush-text` are documented in this file.

## [0.1.0] - 2026-11-29

Initial public release extracted from [PaydaDosh](https://paydadosh.ru). Zero runtime dependencies, Python >= 3.11.

### Added
- **`ingush_text.palochka`**: display (`Ӏ`, U+04C0) and index (`ӏ`, U+04CF) palochka normalization (`normalize_palochka_display`, `normalize_palochka_index`), deterministic OCR palochka repair with optional wordlist verification (`fix_palochka`, `fix_palochka_text`, `wordlist_key`, `load_wordlist`).
- **`ingush_text.normalize`**: stress/brevity mark stripping preserving `й`/`ё` (`strip_stress`), Latin homoglyph folding (`fold_latin_homoglyphs`, `fold_ocr_lookalikes`), search/index keys following the PaydaDosh rules (`normalize_for_search`, `normalize_for_index`, `normalize_definition_safe`), display and dataset cleanup (`clean_for_display`, `clean_text`), `norm_space`, `strip_accents_latin_only`, `is_latin_heavy`.
- **`ingush_text.tokenizer`**: palochka- and diacritic-safe word tokenizer (`tokenize`) plus vowel-length acute signature helpers (`length_marks`, `length_signature`, `WORD_MARKS`).
- **`ingush_text.alphabet`**: 46-letter Ingush alphabet (12 digraphs with `кхь` = `к + хь` split), PUA encoding/decoding, collation keys (`sort_key`, `rev_key`), syllable counter (`syllables`), and glob-like linguistic mask matcher (`compile_mask`, `Mask`, `MaskError`).
- **`ingush_text.translit`**: Cyrillic-to-Latin transliteration (`transliterate`, `transliterate_all`, `palochka_unsure`, `clean_for_translit`) with the 1934 historical scheme and Nichols-based ASCII scheme.
- **`ingush_text.latin1930`**: 1929-1938 Ingush Latin-to-Cyrillic converter (`latin1930_to_cyrillic`; submodule `convert_word`, `iter_tokens`).
- **`ingush_text.numbers`**: vigesimal Ingush numerals up to `10^21 - 1` (`cardinal`, `ordinal`, `class_forms`, `class_variable`, `class_note`, `number_to_words`).
- `.github/workflows/publish.yml`: PyPI trusted publishing (OIDC, no tokens) on a published GitHub Release; manual runs go to TestPyPI only.

### Differences from the PaydaDosh site code
- `normalize_palochka_display`, `clean_text`: a run of two or more lookalikes after Cyrillic becomes a double palochka (`теIIа` -> `теӀӀа`; the site gives `теӀIа`).
- `fix_palochka`: a run of letter lookalikes between Cyrillic letters becomes a double palochka (`теIIа` -> `теӀӀа`, `тIIийрг` -> `тӀӀийрг`; the site leaves them as they are), and a Ukrainian `і` / `І` right after a repaired lookalike is repaired too (`а1і` -> `аӀӀ`; the site gives `аӀі`). `|` / `!` between a lowercase and an uppercase letter is kept (verse breaks `вахар|ДӀадаьккхар`, missing spaces `Дика!Хьо`). Like the site, a `|` / `!` opening a token is never repaired (`ер |сога`, `!хьо`).
- Latin `L` is a palochka lookalike only between two uppercase Cyrillic letters (`ГLАЛГLАЙ` -> `ГӀАЛГӀАЙ`; `Lондон` stays); the site never converts `L` in display text.
- `clean_text` also strips the circumflex: the combining U+0302 (`Ва̂ха` -> `Ваха`) and precomposed Latin letters with it (`êtes` -> `etes`).
- `clean_for_display` returns `Ӏ` (U+04C0) and repairs it only next to Cyrillic; the site function of the same name returns `ӏ` and, in a string with Cyrillic, also turns digits and Latin `1 l L I |` into it (`сантиметр 100` -> `сантиметр ӏ00`).
- `strip_stress`, `strip_accents_latin_only` compose the input (NFC) first: a decomposed accent after a Latin letter is removed, and a decomposed `а` + U+0306 is treated like `ӑ` by `strip_stress`.
- `tokenize` drops a token made only of `|` (`|`, `||`, `|||`; `мотт || лоам` -> `['мотт', 'лоам']`).
- Numerals: `cardinal(True)` is `None`; output uses `Ӏ` unless `palochka="ӏ"` is passed.
