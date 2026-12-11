# Phase 3.1 — Trend chart visualization refinement

Completed for review on 2026-12-06. Phase 4 has not started. No dependencies, environment files, backend aggregation rules or dataset records were changed. No commit or push was made.

## Before and after

| Viewport | Accepted Phase 3 baseline | Final Phase 3.1 |
| --- | --- | --- |
| Desktop, 1440px | [Before](symptom-watch-1440.png) | [After](symptom-watch-phase-3.1-desktop.png) |
| Mobile, 320px | [Before](symptom-watch-320.png) | [After](symptom-watch-phase-3.1-mobile.png) |

The before captures are the retained Phase 3 review artifacts. Final after captures were taken from the production export backed by the actual FastAPI service and inspected. Files ending `phase-3.1-320.png` and `phase-3.1-1440.png` are intermediate captures from before the final mobile plot sizing adjustment; use the final images linked above.

## Behavior

- Both charts initially display the latest 30 dates **in the returned dataset**, currently November 1–30, 2026. This does not use today's wall-clock date.
- The default display is the existing backend trailing seven-day average. Daily counts and averages switch immediately without another request.
- A single shared navigator offers 7D, 14D, 30D, 90D and All presets plus start/end range handles. Handles cannot create a reversed range. Presets are anchored to the latest available date within the applied data scope; short scopes use all available dates.
- The page's upper date and visit filters determine the available source scope and selected snapshot day. The navigator zooms both charts within that scope. It does not change the snapshot cards. Applying source filters resets the chart window to that scope's latest 30 days.
- Both charts use the same date window and selected hover/touch date. Each chart retains its own count scale. Compact inline tooltip readouts replace the large date panel.
- Legends are keyboard-accessible toggle buttons with `aria-pressed`, for every symptom and laboratory series. Hidden series remain available in the legend. Hiding a series does not change any counts.
- Complete lines no longer carry a marker for every day. Only the active date is highlighted. In daily mode, observed-only laboratory evidence retains hollow, disconnected markers. Observed evidence is never fabricated into a seven-day average; unavailable averages remain gaps.
- Responsive SVG coordinate widths and fewer mobile date ticks fit the whole plot into its card. The existing cream, ink, cartoon shadows, colors and typography remain. Table alternatives and explicit unavailable/observed labels remain.

## Data contract and integrity

The existing client requests `rolling_window=7`, so each trends response supplies both original daily counts and backend-calculated averages. `chartValue` picks an existing field; `chartPath` continues to break at nulls. Window helpers only choose indices and slice the returned ordered points. They never sum patients, fill gaps, smooth values locally or alter coverage rules. The existing three endpoints and shared request/error helper remain in use. Identical in-flight bundles remain shared.

The initial request count was three, one per endpoint; preset changes still left it at three. API reconciliation at November 30 matched the displayed two-decimal averages: fever 0.86, cough 1.57, COVID-19 0.57, influenza A 0.86 and influenza B 1.43. The API retains its original full precision. See [actual API evidence](phase-3.1-api-check.json).

At the November 15 cursor, both charts showed the same date. The laboratory readout explicitly showed unknown coverage, unavailable complete counts and raw observed evidence of COVID-19 2, influenza A 1 and influenza B 0. Those observations are not connected complete totals. Gaps around incomplete-feed dates remain visible in both daily and average modes.

All 25 files in the earlier preservation baseline remain byte-identical, including original Phase 1 data, frozen extractor, research fixtures and practice files. No backend files were modified in this phase.

## Verification

- Full backend pytest: **335 passed**, with one existing dependency OpenTelemetry deprecation warning.
- Frontend `npm test`: **37 passed**, including new tests for all preset lengths, latest-30 defaults, short/empty scopes, reversed/out-of-bounds handle clamping and preservation of original API point objects, zeros and missing-day path gaps.
- Production build: passed, including the existing pages and static surveillance route.
- `git diff --check`: passed.
- Native Brave/Chromium browser against the actual local production export and FastAPI API: checked defaults, all five presets, synchronized date axes, daily/average selection, symptom legend toggling, shared start/end handle accessibility actions, simulated touch crosshair updates, actual tooltip values and request reuse.
- After the final responsive change, verified no page overflow at 320, 375, 390, 430, 768, 1024 and 1440 CSS pixels. Plot scroll widths matched their container widths. Representative plot widths: 250 at 320px, 305 at 375px, 320 at 390px, 360 at 430px, 684 at 768px, 914 at 1024px and 1090 at 1440px.
- A mobile SVG viewBox typo was caught during browser verification and corrected before final screenshots. Subsequent browser inspection confirmed valid `0 0 260 300` mobile viewBoxes and matching API tooltip values. Invalid numeric emulation input attempts were discarded and the intended widths were explicitly re-entered and verified. Existing static-export stylesheet preload warnings remain unrelated to chart behavior.

Browser checks use emulated viewports and synthetic touch PointerEvents, not physical devices or a complete screen-reader audit. Large All/daily views can still be dense by choice; presets and averages provide the clearer default. The local test build used the same temporary API URL and ports as Phase 3 without changing `.env.local`.

## Modified-file summary

| File | Purpose |
| --- | --- |
| `frontend/components/surveillance/SurveillanceDashboard.jsx` | Shared chart window, presets, display mode, selected laboratory series and synchronized chart props; removed the large old cursor panel and separate symptom selector |
| `frontend/components/surveillance/SurveillanceTrend.jsx` | Interactive legends, responsive SVG geometry/ticks, active-date-only complete markers and compact tooltip |
| `frontend/lib/surveillance.js` | Presentation-only latest-window and range-clamping helpers |
| `frontend/css/surveillance.css` | Navigator, legend button and compact tooltip styles; responsive plot sizing |
| `frontend/tests/surveillance.test.js` | Window and evidence-preservation regression tests |
| `docs/surveillance/phase-3.1.md` | This review record |
| `docs/surveillance/phase-3.1-api-check.json` | Actual API reconciliation evidence |
| `docs/surveillance/symptom-watch-phase-3.1-*.png` | Final desktop/mobile and intermediate screenshot evidence |

Stop here for Phase 3.1 review; do not proceed to Phase 4 automatically.
