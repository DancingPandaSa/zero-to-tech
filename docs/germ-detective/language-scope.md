# Language scope (v4)

**Germ Lab is English only**, written for users in Australia and the United States. Both spellings and both sets of everyday words are supported (fever/temperature, tummy/stomach, mum/mom, nappies/diapers, dyspnoea/dyspnea).

## What changed from v3

| Area | v3 | v4 |
|---|---|---|
| Frontend | English/Chinese toggle, translations, locale state | Removed. All text is English (`frontend/components/germ-detective/copy.js`); `frontend/tests/copyRules.test.js` checks that no UI string contains CJK characters |
| Extractor | English and Chinese rules | English rules only (`services/symptom_lexicon.py`, `services/nlp/`) |
| Knowledge data | `{"en": …, "zh-TW": …}` | `{"en": …}` only; the repository rejects any other key (`LocalizedText`, `extra="forbid"`) |
| Messages, questions, advice | Chosen by `locale` | Always English |
| Non-English input | Chinese read; other scripts ignored silently | Not read. The response carries `input_notice`: "Germ Detective reads English only. Part of your message is in another language…" |

## API contract (unchanged shape)

- `locale` is still **accepted** on `POST /api/symptoms/analyze` (body) and `GET /api/knowledge/*` (query) so existing clients keep working. It is marked **deprecated** in the OpenAPI schema and is **ignored**: `en` and `zh-TW` both return English. Any other value still returns 422, exactly as before.
- New optional field `input_notice` (string or null) in the analyze response. Adding an optional field does not break clients.
- Tests: `test_legacy_locale_is_accepted_and_ignored`, `test_locale_is_accepted_but_text_is_always_english`, `test_invalid_locale_uses_new_error_format`, `test_non_english_text_gets_an_english_notice`, `test_english_text_has_no_notice`.

How "non-English" is detected: any letter above U+024F (beyond Latin and Latin Extended) in the message (`services/nlp/text.py`, `has_unsupported_letters`). Accented Latin words ("café") are not flagged.

## Post-v4 cleanup

- `frontend/data/mockInfections.json` and its generator now use English campus, department, ward, visit-type and test names (only the `name` fields changed; ids and all lab results are identical). The unused `mockHospitalMap.json` was removed.

## What was kept (historical)

- The bilingual fixture files (`symptom_eval.jsonl`, `symptom_challenge.jsonl`, `symptom_context_dev.jsonl`, `blind/symptom_blind_v1.jsonl`) are unchanged; scripts read their English part (`english_cases`).
- The archived v2 and v3 extractors (with their Chinese rules) in `backend/research/extractor_versions/`.
- Chinese-language design and research documents, marked as historical (see [README.md](README.md)).

## Not done yet

- Emergency words in other languages do not trigger the banner (pending medical rule PMR-7, [medical-safety.md](medical-safety.md)).
