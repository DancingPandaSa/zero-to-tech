import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

import {
    CONFIG,
    generateMockInfections,
    validateMockInfections,
    toJson
} from "../scripts/generate-mock-infections.js";

const committedJson = readFileSync(new URL("../data/mockInfections.json", import.meta.url), "utf8");
const dataset = JSON.parse(committedJson);

test("committed data file matches the generator output (regenerate with npm run mock:infections)", () => {
    assert.equal(toJson(generateMockInfections()), committedJson);
});

test("generator is deterministic for the same seed", () => {
    assert.deepEqual(generateMockInfections(), generateMockInfections());
});

test("a different seed produces different data", () => {
    const other = generateMockInfections({ ...CONFIG, seed: CONFIG.seed + 1 });
    assert.notDeepEqual(other.labResults, dataset.labResults);
});

test("dataset passes referential-integrity and business-rule validation", () => {
    assert.deepEqual(validateMockInfections(dataset), []);
});

test("validator catches invalid records", () => {
    const [first] = dataset.labResults;
    const broken = {
        ...dataset,
        labResults: [
            { ...first, wardId: "NO_SUCH_WARD" },
            { ...first, resultId: "X2", result: "positive" },
            { ...first, resultId: "X3", reportedAt: first.collectedAt },
            { ...first, resultId: "X4", visitType: "emergency" }
        ]
    };
    const problems = validateMockInfections(broken);
    assert.ok(problems.some((p) => p.includes("inpatient without valid wardId")));
    assert.ok(problems.some((p) => p.includes("invalid result")));
    assert.ok(problems.some((p) => p.includes("reportedAt not after collectedAt")));
    assert.ok(problems.some((p) => p.includes("non-inpatient must not have wardId")));
});

test("covers six full months with every pathogen tested each month", () => {
    const months = new Set(dataset.labResults.map((r) => r.collectedAt.slice(0, 7)));
    assert.deepEqual([...months].sort(), ["2026-06", "2026-07", "2026-08", "2026-09", "2026-10", "2026-11"]);

    for (const month of months) {
        for (const { id } of dataset.pathogens) {
            const tested = dataset.labResults.some((r) => r.pathogenId === id && r.collectedAt.startsWith(month));
            assert.ok(tested, `${id} has no tests in ${month}`);
        }
    }
});

test("every ward has data, so ward-level data scopes are testable", () => {
    const wardsWithData = new Set(dataset.labResults.map((r) => r.wardId).filter(Boolean));
    for (const ward of dataset.wards) {
        assert.ok(wardsWithData.has(ward.id), `ward ${ward.id} has no lab results`);
    }
});

test("contains only synthetic identifiers", () => {
    for (const r of dataset.labResults) {
        assert.match(r.patientId, /^MOCK-P\d{5}$/);
        assert.match(r.orderId, /^MOCK-O\d{6}$/);
        assert.match(r.testCode, /^MOCK-/);
    }
});
