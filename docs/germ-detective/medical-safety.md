# Medical safety (v4)

Germ Detective is an educational and research project. It is not a medical device, it has not been clinically validated, and nothing in it has been reviewed by a clinician. This page lists the safety rules the code follows, where each one is enforced, and the medical decisions that are **pending** because only a qualified clinician can make them.

## 1. Rules

| # | Rule | Where it is enforced |
|---|---|---|
| S1 | No diagnosis and no disease probability. All three predictions are "Not available". | `services/prediction_service.py`; `test_predictions_are_never_invented` |
| S2 | Never reassure. No "you are safe", "no emergency", "nothing to worry about", "you don't need a doctor", "low risk". | `docs/germ-detective/forbidden-copy.json`, checked against every backend string (`tests/test_copy_rules.py`) and every frontend string (`frontend/tests/copyRules.test.js`) |
| S3 | covidpred is never used for an individual. Its metrics are research findings, not clinical guarantees. | Research API is read-only (`routers/research.py`); the UI explains why there is no percentage |
| S4 | Medical criteria are not changed by this project. Warning signs and wording come from US CDC pages, quoted verbatim with sources. | `data/medical_knowledge.json`; the app refuses to start if an entry is unsourced |
| S5 | A missed warning sign costs more than an extra reminder. **Uncertain** and **hypothetical** warning signs trigger the emergency banner, like present ones. | `services/triage_rules.py`; `test_each_red_flag_triggers_emergency`, `test_uncertain_and_hypothetical_red_flags_trigger` |
| S6 | Unknown is never treated as absent. | `services/analysis_service.py` starts every symptom as "unknown"; extractor tests |
| S7 | Non-English text is not silently ignored: the response says it was not read. | `input_notice` (`test_non_english_text_gets_an_english_notice`) |
| S8 | Symptom text is never logged. | `test_symptom_text_is_not_logged` |
| S9 | Status, experiencer and temporality stay separate fields. A family member's or a past symptom is still reported as `present`, with context alongside, never rewritten as `absent`. | `schemas/symptoms.py`; `services/nlp/context.py` |

## 2. The safety notice (always visible)

Four statements are shown on the Germ Detective page **before** any analysis and with every result. They sit directly under the input in a normal box (`components/germ-detective/SafetyNotice.jsx`), not in a tooltip and not in a collapsed section. The old collapsed "Limitations" footer was removed.

1. This tool can miss important symptoms, including emergency warning signs.
2. It cannot reliably tell how urgent your situation is.
3. Seeing no warning here does not rule out a serious condition. If you feel very unwell or are worried, contact a medical provider.
4. It is for education and research only. It does not diagnose illness or replace a medical provider.

The backend sends the same four lines first in `limitations` (`services/ui_text.py` `SAFETY_NOTICE`). Tests on both sides check the key phrases, so the two copies cannot drift apart silently.

**Why this matters, with numbers.** On the old blind set, v3 caught only 6 of 15 English warning signs. v4 catches 11 of 15 on that set, but that set guided v4, so the real rate on new text is unknown (see [benchmark-v4.md](benchmark-v4.md)). The page must never imply that "no banner" means "no emergency".

## 3. What happens with the emergency banner

When any warning sign is present or uncertain, the banner (`TriageBanner.jsx`, `role="alert"`, shown first) gives the CDC-based message with emergency numbers (000 Australia, 911 US). Follow-up questions stop. General advice ("this list does not include all possible symptoms…") is shown with every result, banner or not.

## 4. Pending medical rules (need a clinician; not decided by code)

Today's behaviour is deliberately conservative, and each item is pinned by a test so it cannot change by accident. Changing any of them needs clinical review first.

| Id | Question | Current behaviour | Risk of current behaviour | Risk of changing it | Test |
|---|---|---|---|---|---|
| PMR-1 | Should another person's warning sign (family or other) trigger the banner? | Yes | The banner text says "You described…", which is slightly wrong when it is someone else's | The other person may need care right away; suppressing it could delay care | `test_pending_rule_red_flags_still_trigger`, `test_family_red_flag_still_triggers_emergency` |
| PMR-2 | Should a **past** warning sign ("seizures as a teenager") trigger? | Yes | Unnecessary alarm; may train users to ignore the banner | Past events can be relevant (e.g. seizure history); extractor temporality is not perfect (v3 found 4 of 8 past/resolved cues on blind v1) | same |
| PMR-3 | Should a **resolved** warning sign ("I was confused yesterday, it's gone now") trigger? | Yes | As above | A resolved emergency sign can still need assessment (CDC: symptoms that improve then worsen) | same |
| PMR-4 | Should **uncertain / hypothetical** mentions ("what if my lips turn blue?") trigger? | Yes | Alarm for a question | Missing a real but hedged emergency | `test_uncertain_and_hypothetical_red_flags_trigger` |
| PMR-5 | Is a plain "dizzy", "sore tummy" or "fast breathing" a warning sign? | No: only persistent dizziness, persistent/severe abdominal pain, and difficulty breathing count, as in the CDC wording | "He's breathing really fast" (blind v1) is missed | Over-triggering on common mild symptoms | Annotation guidelines v4 §1 |
| PMR-6 | Should the banner wording change when the sign belongs to someone else or to the past? | No; one message | Slightly inaccurate wording | Wording is part of the medical message | — |
| PMR-7 | Non-English input is not read. Should emergency words in other languages trigger anything? | No; an English notice says the text was not read, and the safety notice and general advice are shown | A non-English emergency description gets no banner | Supporting another language needs its own validated rules (the earlier Chinese rules were never clinically validated) | `test_non_english_text_gets_an_english_notice` |

## 5. Known safety-relevant limitations

- Warning-sign recall on genuinely new text is **not known**. Blind v2 is pending (no independent author).
- Remaining known misses on blind v1 (v4): "complains his tummy hurts all the time", "he's breathing really fast", "severe pain in my legs, I can barely walk", "the room is spinning". They are listed, not fixed, because blind v1 must not be used for tuning any further.
- A bare "no" after a comma ("Fever, no.") is read literally (fever present). It causes false positives, not misses.
- No clinician has reviewed the wording, the rules or the pending items above.
