# Testing

## How to run

| What | Command (from) | Needs |
|---|---|---|
| Backend tests | `pytest -q` (`backend/`) | `pip install -r requirements-dev.txt` |
| Frontend tests | `npm test` (`frontend/`) | `npm install` |
| Frontend build | `npm run build` (`frontend/`) | — |
| Extractor benchmark, v2/v3/v4 | `python -m scripts.benchmark_extractor --versions v2 v3 v4 --details` (`backend/`) | runtime packages only |
| v1-style evaluation report | `python -m scripts.evaluate_extractor` (`backend/`) | runtime packages only |
| Try the extractor by hand | `python -c "from services.symptom_extractor import extract; print(extract('my son has a fever'))"` (`backend/`) | — |
| Try the API by hand | `uvicorn main:app --reload` then open http://localhost:8000/docs | runtime packages |

The research tests (`test_research_covidpred.py`) skip themselves when lightgbm or scikit-learn is not installed.

## Counts

| | Before v4 | After v4 |
|---|---|---|
| Backend (pytest) | 201 | 252 |
| Frontend (node --test) | 29 | 31 |

No English test was deleted.

## What the new tests cover

- **Extractor mechanisms** (`test_symptom_extractor.py`): AU/US vocabulary, typos, hyphens, apostrophe-less contractions, answers ("Cough? Nah."), hedges ("…maybe"), pseudo-negation, gap-only negation, not-resolved phrases, past years (onset-aware), experiencer at the end of the phrase, "a temperature of 37.5".
- **Development set v4** (`test_v4_development_set`): all 111 sentences of `symptom_dev_v4_en.jsonl`.
- **Archive** (`test_extractor_archive.py`): v2/v3 files match their hashes; archived v3 reproduces its published blind-v1 result; loading an archive leaves the live lexicon in place.
- **Blind sets** (`test_blind_set.py`): blind v1 unchanged; blind v2 is "Independent Validation Pending" or hash-frozen.
- **Safety** (`test_analyze_api.py`, `test_copy_rules.py`, `copyRules.test.js`): the safety notice is always returned and contains its four statements; no reassuring phrase anywhere; pending medical rules pinned; non-English notice.
- **English-only** (`copyRules.test.js`): no UI string contains CJK characters.

## Removed Chinese runtime tests

Each removed test checked a rule that still exists. It was replaced by an English test of the same rule, or by a test of the new English-only contract.

| Removed (file) | What it checked | Replacement |
|---|---|---|
| `test_chinese_list_with_duration` (test_symptom_extractor.py) | A list of symptoms plus a duration | `test_list_with_duration` ("…fever, cough and muscle aches for the last two days") |
| Chinese cases in `test_negation_and_uncertainty`: 沒有發燒、咳嗽，但喉嚨痛 / 我不咳嗽 / 我好像沒有發燒 / 喉嚨不痛 | List negation, verb negation, uncertainty over negation, "doesn't hurt" | "No fever or cough, but a sore throat" / "I'm not coughing" / "I probably don't have a fever" / "My throat doesn't hurt" |
| Chinese case in `test_longer_term_wins_over_shorter`: 喘不過氣 | Longest match wins | "I can't catch my breath", plus "excruciating muscle pain" |
| Chinese cases in `test_threshold_is_inclusive`: 體溫38.0度 / 37.9度 | 38.0 °C counts, 37.9 does not | "temp 38.0" / "temp 37.9" |
| Chinese cases in `test_duration` (兩天, 十天, 十四天, 一個禮拜, 兩個星期, 昨天開始, 前天開始, 今天早上開始, 今天體溫37.5) | Number words, weeks, relative days, "today" not being an onset | "ten days", "fourteen days", "a couple of weeks", "since last night", "since the day before yesterday", "started this morning", "temp 37.5 today" |
| `test_locale_changes_text` (test_analyze_api.py) | zh-TW locale returns Chinese text | `test_legacy_locale_is_accepted_and_ignored` (locale still accepted, text English) |
| `test_red_flags_carry_a_localized_label` (test_analyze_api.py) | Red-flag label in the chosen language | `test_red_flags_carry_a_label` |
| `test_locale_switches_language` (test_knowledge_api.py) | Knowledge text switches language | `test_locale_is_accepted_but_text_is_always_english` |
| `test_missing_translation_is_rejected` (test_knowledge_repository.py) | Knowledge entry without zh-TW is invalid | `test_missing_or_empty_english_text_is_rejected` (also rejects a leftover `zh-TW` key) |
| `test_messages_follow_locale` (test_triage_rules.py) | Triage messages in the chosen language | `test_messages_are_english_and_name_emergency_numbers` |
| Chinese cases in `copyRules.test.js` | Chinese reassuring phrases are forbidden | Chinese patterns removed from `forbidden-copy.json` together with the Chinese text; English patterns extended (no emergency, no care needed, low risk) |

The Chinese sentences in the fixture files are not deleted; they are skipped by `english_cases()`.

## Manual checks done for v4 (2026-12-06)

Browser checks with headless Chrome on the static build: four pages × seven widths (see [responsive-tables.md](responsive-tables.md)), plus Germ Detective end to end at 320, 375 and 1280 px (safety notice visible before and after analysis, emergency banner, non-English notice, "Cough? Nah." absent, family tag). Clean runtime API check: [dependencies.md](dependencies.md).
