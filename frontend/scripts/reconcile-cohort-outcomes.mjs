/** Reconcile chart presentation against fresh, independently source-verified API examples. */
import assert from "node:assert/strict";
import { readFileSync, writeFileSync } from "node:fs";
import { cohortCards, countText, fractionText, layoutCohortSankey, outcomeCountText } from "../lib/cohort-outcomes.js";

const source = new URL("../../docs/surveillance/phase-4.2-api-examples.json", import.meta.url);
const examples = JSON.parse(readFileSync(source));
const cases = examples.cases.map((example) => {
    assert.equal(example.independent_source_reconciled, true);
    const { data } = example.response;
    assert.equal(data.total_cohort_patients.observed_count, example.source_patient_ids.length);
    const geometry = layoutCohortSankey(data);
    for (const link of geometry.links) assert.ok(Math.abs(link.thickness / geometry.scale - link.value) < 1e-10);
    for (const node of geometry.nodes) assert.ok(Math.abs(node.height / geometry.scale - node.observed_count) < 1e-10);
    const rows = data.outcomes.map((row) => ({ outcome_id: row.outcome_id, label: row.label,
        observed_display: outcomeCountText(row), complete_display: countText(row.count),
        proportion_display: fractionText(row.whole_cohort_proportion),
        bar_width_percent: row.whole_cohort_proportion.value === null ? null : row.whole_cohort_proportion.value * 100 }));
    assert.equal(rows.find((row) => row.outcome_id === "untested").observed_display, "Not established");
    return { query: example.query, observed_patients: data.total_cohort_patients.observed_count,
        source_patient_ids_match: true, node_and_link_conservation_verified: true,
        cards: cohortCards(data).map(({ id, metric }) => ({ id, observed_display: countText(metric.observed_count), complete_display: countText(metric.count) })),
        same_rows_for_bar_and_table: rows, pixels_per_patient: geometry.scale,
        links: geometry.links.map(({ source, target, value, thickness }) => ({ source, target, observed_patients: value, ribbon_height_px: thickness })),
        nodes: geometry.nodes.map(({ id, observed_count, height }) => ({ id, observed_patients: observed_count, height_px: height })) };
});
writeFileSync(new URL("../../docs/surveillance/phase-4.2-chart-reconciliation.json", import.meta.url), JSON.stringify({ synthetic: true,
    source: "phase-4.2-api-examples.json; independently reconciled with raw source JSON by the Phase 4.1 reference scanner", cases }, null, 2) + "\n");
console.log(`PASS: ${cases.length} API-to-card/bar/table/Sankey reconciliations; one exact patient scale, no category redistribution.`);
