# Phase 5.6 — Remediation Plan

Scope: the nine findings in the [authoritative final review](phase-5.5-final-independent-review.md). No new research, methodology changes, data regeneration or Phase 6 work. Existing uncommitted changes are recorded in phase-5.6-evidence.json and preserved.

## Baseline

Before production changes: 449 backend tests passed (one existing telemetry warning), 47 frontend tests passed, and the production static export succeeded using a process-local NEXT_PUBLIC_API_URL. Seven frozen v4 hashes match. Read-only reproduction checks and source hashes are recorded in the evidence file. No configuration file was changed.

The repository has no on-disk AGENTS.md at its root or checked parents; the user's supplied AGENTS.md instructions remain applicable. Existing architecture/design documents, Phase 5.5 guide/review and independent review/evidence were read. Historical design proposals do not override the current artifact definitions.

## Remediation matrix

| ID / severity | Component and location | Root cause | Proposed correction | Regression test | Acceptance criteria | Final status |
| --- | --- | --- | --- | --- | --- | --- |
| R1 Medium | backend/services/research_lab_service.py::_explorer | Non-symptom paths default to lab coverage, including visits | Select the independent feed from the validated series family, for count and rate measures | All 31 series' outer coverage; missing/partial/true-zero visit boundaries | Outer coverage agrees with its source feed; missing remains null and true zero stays zero | Resolved |
| R2 Medium | research_lab_repository.py; research_lab_service.py::response | Parsed cache and provenance are read independently | Cache validated data and digest together; serve provenance from that snapshot, with explicit process-cache reset and bundle identity | Warm-cache disposable mutation, cold invalidation rejection, complete catalog provenance | Returned data/digests stay paired; reset rejects changed invalid bytes; no private paths | Resolved |
| R3 Medium | Shared.jsx::ResearchChart | Observer assumes a host in the empty return path | Keep a stable host for empty/populated transitions and guard observer setup; explain all-unavailable state | Actual mounted empty/populated/transition lifecycle in isolated browser harness | No null observe, cleanup disconnects, no fabricated values | Resolved |
| R4 Medium | Shared.jsx::ResearchChart | Markers ignore series visibility and plot bounds | Bind markers to visible primary series; clip plot marks; retain exact source tables | Mounted hide-primary/all/restore interaction, null paths, clip reference | Hidden series leaves no markers; restoring preserves exact values/styles | Resolved |
| R5 Medium | _catalog; ResearchLab.jsx | One catalog load gates all sections | Build selection metadata independently per section with per-section availability; retain healthy sections | Missing benchmark/lag simulations and section UI states | Catalog returns healthy phase metadata despite another phase failure; failing section explicit | Resolved |
| R6 Medium | TimeMachine.jsx; research-lab.css | Light orange has 2.668:1 surface contrast | Scope a darker research-only Influenza A line token; preserve orange identity, dashes and labels | Numeric contrast checks on surface/cream/truth band; browser readability | At least 3:1 graphical contrast in checked contexts; unrelated pages unchanged | Resolved |
| R7 Low | frontend/tests | No mounted component lifecycle/interaction coverage | Add isolated browser harness built with already installed Next Babel/webpack and React; keep unit suite | Mounted state/legend/observer tests and keyboard/native browser checks | Explicit pass/fail harness and honest limits, without new dependency | Addressed: nine mounted checks; broader audit limitations documented |
| R8 Low | research_lab.py response; method metadata | Broad JSON contract and generic definitions | Bind snapshot provenance to returned bytes while preserving API fields; defer exhaustive payload and method-contract expansion | API metadata/provenance and existing source census | Low-risk metadata improves traceability without rewriting historical schemas | Partially addressed; broader schema/method contract work deferred |
| R9 Low | full-period chart | Dense 183-day mobile view | Improve axis formatting and unavailability explanations within chart fixes; defer new date-window controls | Narrow labels/format tests and screenshots | Readable labels and exact table alternative; no new aggregation or research feature | Partially mitigated; display window and numeric tick refinements deferred |

## Test sequence and boundaries

Record failing targeted assertions before production fixes. Implement small corrections, rerun those tests, then run the full backend/frontend suites and production export. The browser harness is test-only, not a deployed route or educational simulation. It must report genuine DOM mounts separately from unit/source checks and manual browser checks.

The snapshot cache will be intentionally process-local: a cache reset/restart is the explicit bundle-replacement boundary. A valid cached snapshot may continue to serve after an on-disk edit, but its provenance must remain the digest that was validated for those returned bytes. No automatic source reload, new cache framework or untrusted file parameter is introduced.

Final status, exact test-count changes, screenshots, protected-file checks and any approval-blocked work will be recorded in phase-5.6-review.md and phase-5.6-evidence.json. No fix is allowed to change frozen research artifacts or approved metric definitions.

## Completion

All six Medium findings are resolved. Final verification: 458 backend tests, 51 frontend unit tests, nine separately executed mounted-browser checks, production build and all four reproduction checks passed. Seven frozen v4 hashes match; exactly seven intended existing production files changed among 962 snapshotted files. See [review](phase-5.6-review.md) and [evidence](phase-5.6-evidence.json) for executed results, screenshots, protected hashes, limitations and individual Low-finding deferrals. Phase 6 remains unstarted.
