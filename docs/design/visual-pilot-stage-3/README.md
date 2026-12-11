# Visual Pilot Stage 3: Germ Detective

Status: **approved 2026-12-10.** Nothing has been committed, pushed or deployed.
Stage 4 (Research Lab) has not started.

Evidence: [`evidence.json`](evidence.json). Screenshots: [`screenshots/`](screenshots/).
Earlier reports: [Stage 1](../visual-pilot-stage-1/README.md), [Stage 2](../visual-pilot-stage-2/README.md).
Learning guide: sections 11.14 to 11.17.

---

## 1. Summary

| Area | Result |
|---|---|
| Scope | Germ Detective: page header, symptom input, safety notice, emergency banner, follow-up questions, detected symptoms, model estimates, "when to get help", Test Explorer, Prevention, research notes, loading and error states, footer. |
| Removed from view | Mascots, emoji, step glyphs ①–⑦, the nicknames "Covy" and "Fluffy", pop-in and walking animations, and the counting percentage. The files and data are kept. |
| Not touched | Safety notice text, emergency banner and warning signs, "Not available" reasons, research-notes text and sources, reducer, request body, API calls. No Research Lab file. No backend file. |
| Data | 12 flows were compared with the Stage 2 build, and every displayed value is identical. One flow uses synthetic estimates to exercise the percentage meter (section 6). |
| Other pages | Virus Tracker, Symptom Watch, Infection Map and Research Lab have identical computed styles, whether loaded directly or reached from Germ Detective. Home is identical on direct load. After navigation it differs only by an old style leak, which is now gone (section 5). |
| Tests | Frontend 65/65, backend 458 passed, mounted research regressions 9/9, reproducibility PASS (15, 18, 18, 94), build OK, `git diff --check` clean. |
| Your work | The 11 uncommitted diffs from before Stage 1 are byte-identical. Frozen v4 modules and manifests match. |

## 2. Changed files (16 modified, none added or removed)

| File | Change |
|---|---|
| `app/detective/page.jsx` | `.gl-scope` page with a visible `PageHeader` h1 (it replaces the hidden h1 and the cartoon header). |
| `data/pageData.js` | New `detectiveData` (eyebrow, title, dek, meta). |
| `components/germ-detective/copy.js` | The approved wording changes (table in section 3). The tagline was removed. |
| `components/GermDetective.jsx` | Cartoon header, mascot mood and pop-in effect removed. State, reducer, request and API flow unchanged. |
| `components/germ-detective/StatusPanels.jsx` | Loading and error use the scientific `StatePanel` (`role="status"` / `role="alert"`). The error panel keeps the code, request ID and Retry button. |
| `SymptomInput.jsx`, `FollowUpQuestions.jsx`, `DetectedSymptoms.jsx`, `KnowledgeSections.jsx`, `ResearchNotes.jsx` | Emoji, mascots, step glyphs and animation hooks removed. Headings move up one level (h3 → h2, h4 → h3). |
| `PredictionResults.jsx` | Mascot, "?" mask and nickname removed. The percentage uses `formatNumber` and appears at once. |
| `TriageBanner.jsx`, `SafetyNotice.jsx` | ⚠️ and 🛟 become line icons (`alert`, `info`), hidden from screen readers. |
| `css/germ-detective.css` | Rewritten with `--gl-*` tokens. Every rule is scoped to `.germ-detective`. |
| `tests/copyRules.test.js` | The page header must also pass the forbidden-copy patterns and be English only. |
| `tests/scientific-design.test.js` | `germ-detective.css` is added to the scoping test. The selector parser now splits on top-level commas only, so `:is(a, b)` stays one selector. |

The docs are new: this report, `evidence.json`, 20 screenshots, and learning-guide sections 11.14 to 11.17.

## 3. Wording changes (as approved)

| Before | After |
|---|---|
| Tell me your clues | Describe your symptoms |
| Investigate! | Analyse symptoms |
| Searching for clues… | Analysing… |
| The detective has a few questions | A few follow-up questions |
| Continue investigating / Update investigation | Continue / Update analysis |
| Clues found | Detected symptoms |
| Suspects lineup | Model estimates by virus |
| Germ-fighting tips | Prevention |
| Oops… | The analysis could not be completed. |
| Opening the lab notebook… | Loading research notes… |

Unchanged on purpose: research-notes text (including "So the detective shows 'Not available'") and all other
text that comes from the backend. After approval, one backend line was changed to match: "Check the clues and
correct them if needed" now reads "Check the detected symptoms and correct them if needed" (`backend/services/ui_text.py`,
`LIMITATIONS`; not one of the four `SAFETY_NOTICE` statements). Backend tests: 458 passed.

## 4. Screenshots

| View | Files |
|---|---|
| Before / after, emergency result, top of page | `before-emergency-1440-top.jpg`, `after-emergency-1440-top.jpg` |
| Before / after, full page | `before-emergency-{1440,768,390}.jpg`, `before-idle-1440.jpg`, `before-followup-390.jpg`; `after-emergency-{1440,1280,901,899,768,390,375}.jpg` |
| After, other states | `after-idle-{1440,390}.jpg`, `after-followup-{1440,390}.jpg`, `after-followup-390-questions.jpg` |
| After, research notes | `after-research-notes-1280.jpg` |

## 5. One change seen on another page: an old style leak is gone

The old stylesheet had one unscoped rule: `.gd-virus { animation: gd-bob … }`. Next.js keeps a page's CSS
loaded after client-side navigation. So after you had visited Germ Detective, three of the home page's mascots
started bobbing. They did not bob when home was loaded directly. The rewritten file scopes every rule, and a test
enforces it. Home now looks the same however you reach it. Its direct-load styles were identical before and after.

## 6. Data integrity

Both builds ran against the same local backend. Each flow used the real controls and extracted every displayed
value. That includes each detected symptom's status, context and evidence, the facts line, the follow-up
questions and options, each estimate or "Not available" reason, the emergency banner and warning signs, the
advice, the safety items, the tests, the tips, the research figures and tables, and the disclaimer.

1. idle (tests, tips and research notes loaded);
2–3. "I have a fever, cough and headache.", once answering the follow-up questions and once skipping them;
4–5. "I have a sore throat but no fever.", answered and skipped;
6–7. "My son has had a cough for two days.", answered and skipped;
8. fever with shortness of breath and chest pain (emergency banner);
9. confusion and unable to stay awake (emergency banner);
10. symptom cards only (one Yes, one No);
11. a correction of a detected symptom followed by "Update analysis";
12. synthetic estimates.

All 12 are identical, with no console errors.

**Why flow 12 exists:** the model registry approves no model, so every real response shows "Not available" and
the percentage meter never appears. Flow 12 rewrites the real response's predictions inside the page to
synthetic values: 0.2345 "ok", one "insufficient data", and one left as returned. Both builds show the same
visible "23%", the same spoken "23%", the same bar width (23.45%) and the same reasons. No backend or registry
file was changed.

## 7. Accessibility results

| Check | Result |
|---|---|
| Text contrast (measured in the browser against each element's real background) | 637 text elements in three states, with no failures. The lowest is 4.67:1, for secondary text on the page background. |
| Tints | Secondary grey was 4.39–4.41:1 on the alert and accent tints, so on tinted surfaces it now uses the main text colour. |
| Research chart | The two blue shades are ΔE 24.8 apart (23.9–25.4 under simulated CVD). The light shade is 2.89:1 on white, so every value also has a direct label and a table view (unchanged design). |
| Not colour alone | Symptom cards and detected symptoms show a status word, a mark (✔ ✘ ? ·) and a border style (solid, dashed or dotted). Options are native radios. The emergency banner has a heading, an icon and `role="alert"`. |
| Keyboard | Follow-up and emergency states, 90 Tab stops each: every stop is named and shows a 2 px focus ring. |
| Touch targets at 390 and 375 px | Every button, summary, textarea and option label is ≥ 44 px tall. The 18 px radio inputs sit inside 44 px labels, which are the hit area. All source links are ≥ 24 px. |
| Headings | h1 page title → h2 sections → h3 items, with no skipped level. |
| Live regions | A polite announcement ("Analysis complete. N symptom(s) detected.") and `role="alert"` on the emergency banner, both as before. |
| Motion | No decorative motion remains. The remaining 120 ms colour and chevron transitions are turned off under `prefers-reduced-motion`. |

Not claimed: full WCAG conformance. No screen-reader session and no physical-device test was performed.

## 8. Limitations and open items

* No screen-reader or physical-device audit.
* The research-notes heading "So the detective shows 'Not available'" keeps the old voice, as planned (research text unchanged).
* `Mascots.jsx` is still used by the home page, Infection Map and the cartoon `StatePanel`. `AnimatedNumber.jsx`,
  `lib/motion.js` and the emoji maps in `copy.js` (`TEST_ICONS`, `PREVENTION_ICONS`) are now imported nowhere.
  They were kept, as instructed; deleting them is your decision.
* `frontend/out/` (git-ignored) holds a verification build pointing at a temporary API address. Rebuild with your
  usual settings before serving it.

## 9. Proposed next steps (after your approval)

1. A screen-reader pass on the Virus Tracker, Symptom Watch and Germ Detective.
2. Stage 4: Research Lab, after you commit your own work there.
