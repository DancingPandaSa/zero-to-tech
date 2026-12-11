# Phase 4.1 cohort contract — documented before implementation

This is an experimental, descriptive synthetic-cohort analysis, not a clinical follow-up standard, a diagnosis or an individual infection probability. All outcome statements are conditional on the observed linked cohort. No daily aggregate counts are joined to infer patient relationships.

## Selection and time boundaries

`selection` is one canonical symptom, `total_symptomatic` (any tracked qualifying symptom), or `ili` (the existing prototype definition). Select visible encounters within inclusive visit-date bounds in Asia/Taipei, optionally filtered by visit type. Qualifying symptom observations must be present, current, self, explicitly linked by both encounter and patient IDs, and observed no later than `as_of`. ILI reuses existing eligibility logic and hides temperature until measured. Choose one earliest qualifying encounter per patient **inside the requested range**, ordered by timestamp and then encounter ID. This is not a first-ever illness episode. A later nonqualifying or qualifying encounter cannot contribute laboratory records to that index encounter.

The experimental window is exactly **168 elapsed hours**, `[index visited_at, index visited_at + 168 hours)`, compared in UTC. Collection at the start is eligible; collection exactly at the end is excluded. All calendar collection dates touched by that half-open interval require coverage, commonly eight dates when the visit is not midnight. The date range selects index encounters; it does not truncate their follow-up.

Only latest visible logical-result revisions (`available_at <= as_of`) are used. A result finalized or reported after window closure may count if its specimen was collected within the window and it is available by `as_of`. Orders do not substitute for specimens. Uncollected orders placed within the window are retained as unresolved testing context, not negative specimens. Collected records outside the window are excluded even if their order was within it.

## Coverage, maturity and linkage

Mature/assessable follow-up requires all of: the window has closed by `as_of`, every touched collection day has an explicit complete audit event known by `as_of`, and usable explicit linkage. No five-day grace period is invented by this analysis; the existing simulated feed's own reconciliation timing controls availability. Dates outside the coverage manifest remain unavailable, including follow-up beyond the source period. Immature time, incomplete/unknown/missing coverage, and future dates stay in the denominator as incomplete follow-up. Time-closed patients are also reported separately for clarity.

The original strict repository rejects malformed source records and invalid foreign keys rather than accepting them as healthy data. The cohort layer also defensively quarantines visible lab records with missing/orphan encounter references or patient mismatches affecting a selected patient/index; the patient stays in the total and is counted as linkage-excluded. Legitimate lab records linked to a different known encounter are ignored, never reattached by patient ID. No cross-encounter episode relationship is inferred. Valid current source records should have zero linkage exclusions.

Symptom coverage is evaluated independently for the whole requested index range. `total_cohort_patients.observed_count` is the exact selected observed cohort; its complete `count` is null when index-feed completeness is unavailable. All partition accounting uses this observed cohort, with explicit denominators, not an assumed full hospital population. Historical symptom availability still uses observation time as a proxy because ingestion histories were not supplied.

## Mutually exclusive outcome precedence

Apply these rules to each selected patient, in order:

1. Linkage-excluded: quarantine an invalid explicit relationship.
2. Unknown/unavailable: follow-up time or collection-feed coverage is incomplete.
3. Unknown/unavailable: no visible eligible linked specimen/order evidence. The collected-result manifest does **not** establish a complete order inventory; absence therefore cannot prove untested.
4. Multiple pathogens detected: at least two distinct targets have a visible definitive positive within the eligible specimens. This does not prove simultaneous infection in the same specimen.
5. Pending only: all visible eligible evidence is pending, including uncollected pending orders placed in the window.
6. Incomplete or indeterminate testing: any pending, cancelled, uncollected or indeterminate item, or fewer than three definitively evaluated targets. A known single positive may coexist with incomplete testing and remains in pathogen-specific observed positives.
7. COVID-19 only / Influenza A only / Influenza B only: exactly one positive target, all three targets definitively evaluated, no unresolved item, with the other two negative.
8. Negative for all three targets: all three have definitive negative evidence and no positive or unresolved item.

For repeat specimens, any visible definitive positive for a target wins over negative results from **different** logical results. For revisions of the **same** logical result only its latest available revision counts, so a correction may retract a positive. Multiple targets count a patient once in the mutually exclusive multiple-pathogen group and once in each applicable pathogen-specific numerator.

The requested `untested` category is included in the contract but unavailable (`count=null`, `observed_count=0`, proportion=null) with the present source: a complete order inventory or explicit no-testing ascertainment is absent. No new evidence is invented and no original data/coverage is changed. A confirmed untested classification is reserved for a separately approved ascertainment source; this limitation is visible in warnings and the learning guide.

## Metrics and conservation

Total observed cohort = mature/assessable + incomplete follow-up + linkage-excluded. Outcome `observed_count` values, including unknown and linkage-excluded, sum to the same total. Mature here means assessable collection follow-up, not necessarily a finalized complete three-target panel; pending/incomplete testing remains possible. Counts of time-closed windows are separate.

Outcome proportions use **all observed cohort patients** as denominator, including unavailable and excluded patients. For the unavailable untested category the numerator and value are null, not a fabricated zero. These proportions describe classification accounting, not disease conversion probabilities. The complete underlying-cohort counts are gated separately from observed counts.

Pathogen positives distinguish `observed_count` (visible linked positive patients, including those with incomplete follow-up) from complete `count` (null unless index coverage, follow-up and linkage permit full ascertainment). COVID-19-only is never substituted for all COVID-19-positive patients.

Observed finalized-patient positivity is calculated separately for each pathogen: distinct observed cohort patients with at least one eligible definitive positive divided by distinct observed cohort patients with at least one eligible definitive positive or negative for that pathogen, using latest visible revisions. Repeat specimens count once per patient/target. Indeterminate-only, pending-only and untested patients are not in this denominator. A zero denominator yields null. This is explicitly an observed finalized-tested subset, not a whole-cohort proportion, laboratory-item positivity, or a population prediction.

Sankey values count the observed cohort: one root flows to assessable, incomplete-follow-up or linkage-excluded stage nodes, then to exclusive outcome nodes. Every patient's unit flow is preserved, including unknowns. Root outflow, stage inflow/outflow and total outcome inflow must reconcile. No frontend Sankey is implemented in this phase.
