import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { cohortCards, cohortQuery, countText, fractionText, layoutCohortSankey, outcomeColor, outcomeCountText, validateCohortFlows, wrapLabel } from "../lib/cohort-outcomes.js";

// Actual independently reconciled API cases, not invented UI statistics.
const cases = JSON.parse(readFileSync(new URL("../../docs/surveillance/phase-4.1-reconciliation.json", import.meta.url))).cases;
const data = cases[0].api_response.data;

test("all real API cases conserve flow and use one exact pixels-per-patient scale", () => {
    for (const example of cases) {
        const source = structuredClone(example.api_response.data);
        const before = structuredClone(source);
        assert.equal(validateCohortFlows(source), true);
        const layout = layoutCohortSankey(source);
        for (const node of layout.nodes) assert.ok(Math.abs(node.height - node.observed_count * layout.scale) < 1e-10);
        for (const link of layout.links) assert.ok(Math.abs(link.thickness - link.value * layout.scale) < 1e-10);
        assert.equal(layout.nodes.length, source.sankey.nodes.filter((node) => node.observed_count > 0).length);
        assert.equal(layout.links.length, source.sankey.links.filter((link) => link.value > 0).length);
        for (const layer of ["cohort", "follow_up", "outcome"]) {
            const nodes = layout.nodes.filter((node) => node.layer === layer);
            for (let i = 1; i < nodes.length; i++) assert.ok(nodes[i].y - (nodes[i - 1].y + nodes[i - 1].height) >= 55.9999);
        }
        assert.deepEqual(source, before);
    }
});

test("invalid flows, partitions and displayed fractions fail instead of being redistributed", () => {
    const corruptions = [
        (d) => { d.sankey.links[0].value++; },
        (d) => { d.sankey.nodes.push(d.sankey.nodes[0]); },
        (d) => { d.sankey.links[0].source = "missing"; },
        (d) => { d.mature_cohort_patients.observed_count++; },
        (d) => { d.outcomes[0].observed_count++; },
        (d) => { d.outcomes[0].whole_cohort_proportion.value = 0.9; },
        (d) => { d.pathogen_positive_patients[0].observed_finalized_patient_positivity.denominator = 1; }
    ];
    for (const corrupt of corruptions) { const copy = structuredClone(data); corrupt(copy); assert.throws(() => layoutCohortSankey(copy)); }
});

test("unavailable untested counts stay unavailable and genuine zeros retain their meaning", () => {
    const untested = data.outcomes.find((row) => row.outcome_id === "untested");
    assert.equal(outcomeCountText(untested), "Not established");
    assert.equal(countText(null), "N/A");
    assert.equal(countText(0), "0");
    assert.match(fractionText(untested.whole_cohort_proportion), /^Not established \(N\/A \/ /);
    assert.equal(fractionText({ value: 0, numerator: 0, denominator: 5 }), "0% (0 / 5)");
    assert.equal(fractionText({ value: null, numerator: 0, denominator: 0 }), "Not established (0 / 0)");
});

test("cards use API metrics, keeping all-positive and exclusive-only figures distinct", () => {
    const cards = cohortCards(data);
    assert.equal(cards.length, 7);
    assert.equal(cards.find((card) => card.id === "total").metric, data.total_cohort_patients);
    assert.equal(cards.find((card) => card.id === "COVID19").metric, data.pathogen_positive_patients[0]);
    assert.ok(cards.find((card) => card.id === "COVID19").metric.observed_count > data.outcomes.find((row) => row.outcome_id === "covid19_only").observed_count);
    const positive = data.pathogen_positive_patients[0];
    assert.notEqual(positive.observed_finalized_patient_positivity.denominator, positive.whole_cohort_observed_positive_proportion.denominator);
});

test("cohort queries reuse only matching page semantics and preserve explicit historical offsets", () => {
    const scope = cases[0].api_response.meta.filters;
    const query = cohortQuery({ ...scope, selected_date: "2026-06-01", rolling_window: 7 }, { selection: "ili", as_of: "2026-06-05T06:33:00+08:00" });
    assert.deepEqual(Object.keys(query).sort(), ["as_of", "end_date", "follow_up_days", "selection", "start_date", "visit_type"]);
    assert.equal(query.selection, "ili"); assert.equal(query.follow_up_days, 7);
    assert.equal(query.as_of, "2026-06-05T06:33:00+08:00");
    assert.equal(cohortQuery(scope, { selection: "fever", as_of: "" }).as_of, scope.as_of);
    assert.equal(outcomeColor("covid19_only"), "var(--color-covid-line)");
    assert.equal(outcomeColor("influenza_b_only"), "var(--color-influenza-b-line)");
    assert.equal(outcomeColor("unknown_unavailable"), "var(--color-ink-muted)");
    assert.ok(wrapLabel("Incomplete or indeterminate testing").length > 1);
});

test("outcomes client encodes the approved query, deduplicates in-flight calls and retains request errors", async (t) => {
    const old = process.env.NEXT_PUBLIC_API_URL;
    process.env.NEXT_PUBLIC_API_URL = "http://api.test";
    const api = await import("../lib/api.js?cohort-test");
    if (old === undefined) delete process.env.NEXT_PUBLIC_API_URL; else process.env.NEXT_PUBLIC_API_URL = old;
    const calls = [];
    t.mock.method(globalThis, "fetch", async (url, options) => { calls.push({ url: new URL(url), options }); return { ok: true, json: async () => cases[0].api_response }; });
    const params = cohortQuery(cases[0].api_response.meta.filters, { selection: "fever", as_of: "2026-06-05T06:33:00+08:00" });
    const first = api.getSurveillanceOutcomes(params);
    assert.equal(first, api.getSurveillanceOutcomes({ ...params }));
    assert.equal((await first).data.total_cohort_patients.observed_count, data.total_cohort_patients.observed_count);
    assert.equal(calls.length, 1);
    assert.equal(calls[0].url.pathname, "/api/surveillance/outcomes");
    assert.equal(calls[0].url.searchParams.get("as_of"), params.as_of);
    assert.equal(calls[0].url.searchParams.get("follow_up_days"), "7");
    assert.ok(calls[0].options.headers["X-Request-ID"]);
    globalThis.fetch.mock.mockImplementation(async () => ({ ok: false, status: 422, headers: new Headers(), json: async () => ({ error: { code: "INVALID_REQUEST", message: "Invalid historical cutoff", request_id: "cohort-error" } }) }));
    await assert.rejects(api.getSurveillanceOutcomes(params), (error) => error.code === "INVALID_REQUEST" && error.requestId === "cohort-error");
    globalThis.fetch.mock.mockImplementation(async () => { throw new Error("offline"); });
    await assert.rejects(api.getSurveillanceOutcomes(params), (error) => error.code === "NETWORK_ERROR" && Boolean(error.requestId));
});
