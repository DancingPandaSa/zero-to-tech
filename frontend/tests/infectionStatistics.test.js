import { test } from "node:test";
import assert from "node:assert/strict";
import { summarizeInfections } from "../lib/infectionStatistics.js";

const row = (patientId, date, result = "Positive", pathogenId = "COVID19") =>
    ({ patientId, pathogenId, result, collectedAt: `${date}T00:30:00+08:00` });

test("positivity counts repeat tests; new cases use first positives across the full dataset", () => {
    const rows = [row("A", "2026-11-01"), row("A", "2026-11-03"),
        row("B", "2026-11-03"), row("C", "2026-11-03", "Negative"),
        row("A", "2026-11-03", "Positive", "FLU_A"),
        row("D", "2026-11-03", "Pending"), row("E", "2026-11-03", "Positive", "RSV")];
    const s = summarizeInfections(rows.reverse(), "2026-11-03", "2026-11-04");
    assert.equal(s.statistics[0].positiveTests, 2);
    assert.equal(s.statistics[0].totalTests, 3);
    assert.equal(s.statistics[0].positivityRate, 2 / 3 * 100);
    assert.equal(s.statistics[0].newCases, 1);
    assert.equal(s.statistics[1].newCases, 1);
    assert.equal(s.daily[0].total, 2);
    assert.equal(s.daily[0].date, "2026-11-03");
    assert.equal(s.daily[1].total, 0);
});

test("date boundaries include both endpoints and preserve source timezone", () => {
    const s = summarizeInfections([row("A", "2026-10-31"), row("B", "2026-11-01"),
        row("C", "2026-11-02"), row("D", "2026-11-03")], "2026-11-01", "2026-11-02");
    assert.equal(s.statistics[0].newCases, 2);
    assert.equal(s.statistics[0].totalTests, 2);
    assert.equal(s.daily.length, 2);
});

test("no tests has a null rate; negative-only tests have a zero rate", () => {
    const s = summarizeInfections([row("A", "2026-11-01", "Negative")], "2026-11-01", "2026-11-01");
    assert.equal(s.statistics[0].positivityRate, 0);
    assert.equal(s.statistics[1].positivityRate, null);
    assert.equal(s.daily[0].total, 0);
    assert.equal(summarizeInfections([], "2026-11-01", "2026-11-01").statistics[0].totalTests, 0);
});

test("rejects missing, reversed and impossible dates", () => {
    for (const [start, end] of [["", "2026-11-01"], ["2026-11-02", "2026-11-01"], ["2026-02-30", "2026-11-01"]]) {
        assert.throws(() => summarizeInfections([], start, end));
    }
});


test("daily chart counts distinguish positive tests from first-positive cases", () => {
    const s = summarizeInfections([row("A", "2026-11-01"), row("A", "2026-11-01"),
        row("B", "2026-11-01", "Negative"), row("C", "2026-11-01", "Positive", "FLU_A"),
        row("C", "2026-11-01", "Negative", "FLU_B")], "2026-11-01", "2026-11-02");
    assert.equal(s.daily[0].tests.COVID19, 3);
    assert.equal(s.daily[0].positives.COVID19, 2);
    assert.equal(s.daily[0].COVID19, 1);
    assert.equal(s.daily[0].tests.FLU_A + s.daily[0].tests.FLU_B, 2);
    assert.deepEqual(s.daily[1].tests, { COVID19: 0, FLU_A: 0, FLU_B: 0 });
});
