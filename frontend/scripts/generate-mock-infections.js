/**
 * Synthetic respiratory-infection lab data generator.
 *
 * Input  : CONFIG below (fixed seed, so every run produces identical output).
 * Process: build reference data → simulate weekly testing episodes whose
 *          infection probability follows a seasonal curve per pathogen →
 *          apply test sensitivity/specificity → validate the dataset.
 * Output : data/mockInfections.json
 *
 * The record layout loosely follows a hospital COVID-19 / influenza lab report
 * (one row per result item), but every value is synthetic: no real patients,
 * staff, hospital campuses or order numbers are used.
 *
 * Usage: npm run mock:infections
 */

import { writeFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const DAY_MS = 24 * 60 * 60 * 1000;
const MINUTE_MS = 60 * 1000;

export const CONFIG = {
    seed: 20261201,
    periodStart: "2026-06-01",
    periodEnd: "2026-11-30",
    // Testing episodes per week when no pathogen is circulating; rises with activity.
    baseEpisodesPerWeek: 11,
    // Share of inpatient episodes that get a repeat test a few days later.
    followUpTestRate: 0.15,
    utcOffset: "+08:00"
};

// ---------------------------------------------------------------------------
// Reference data (also the basis for future data-scope rules: hospital /
// department / ward). Names are fictional.
// ---------------------------------------------------------------------------

export const CAMPUSES = [
    { id: "MAIN", name: "Main Campus" },
    { id: "BRANCH", name: "Branch Campus" }
];

export const DEPARTMENTS = [
    { id: "MED", name: "Internal Medicine" },
    { id: "SURG", name: "Surgery" },
    { id: "PED", name: "Pediatrics" },
    { id: "ER", name: "Emergency Department" }
];

// admissionWeight: relative share of tested inpatients (respiratory wards test more).
export const WARDS = [
    { id: "5A", name: "5A Internal Medicine Ward", departmentId: "MED", campusId: "MAIN", beds: 40, admissionWeight: 14 },
    { id: "5B", name: "5B Internal Medicine Ward", departmentId: "MED", campusId: "MAIN", beds: 40, admissionWeight: 12 },
    { id: "6A", name: "6A Respiratory Medicine Ward", departmentId: "MED", campusId: "MAIN", beds: 36, admissionWeight: 18 },
    { id: "MICU", name: "Medical ICU", departmentId: "MED", campusId: "MAIN", beds: 16, admissionWeight: 10 },
    { id: "7A", name: "7A General Surgery Ward", departmentId: "SURG", campusId: "MAIN", beds: 40, admissionWeight: 7 },
    { id: "7B", name: "7B Orthopedic Ward", departmentId: "SURG", campusId: "MAIN", beds: 36, admissionWeight: 5 },
    { id: "3A", name: "3A Pediatric Ward", departmentId: "PED", campusId: "MAIN", beds: 30, admissionWeight: 14 },
    { id: "B2", name: "Branch 2F General Medicine Ward", departmentId: "MED", campusId: "BRANCH", beds: 30, admissionWeight: 8 },
    { id: "B3", name: "Branch 3F General Surgery Ward", departmentId: "SURG", campusId: "BRANCH", beds: 30, admissionWeight: 4 }
];

export const VISIT_TYPES = [
    { id: "inpatient", name: "Inpatient" },
    { id: "emergency", name: "Emergency" },
    { id: "outpatient", name: "Outpatient" }
];

export const PATHOGENS = [
    { id: "COVID19", name: "COVID-19", group: "COVID-19" },
    { id: "FLU_A", name: "Influenza A", group: "Influenza" },
    { id: "FLU_B", name: "Influenza B", group: "Influenza" },
    { id: "RSV", name: "RSV", group: "RSV" }
];

export const TEST_METHODS = [
    { id: "rapid", name: "Rapid antigen" },
    { id: "pcr", name: "PCR" }
];

export const LAB_TESTS = [
    { code: "MOCK-FLUAG", name: "Influenza A/B rapid antigen test", method: "rapid", pathogenIds: ["FLU_A", "FLU_B"], turnaroundMinutes: [15, 60] },
    { code: "MOCK-COVAG", name: "SARS-CoV-2 rapid antigen test", method: "rapid", pathogenIds: ["COVID19"], turnaroundMinutes: [15, 45] },
    { code: "MOCK-RESPPCR", name: "Influenza A/B + RSV PCR", method: "pcr", pathogenIds: ["FLU_A", "FLU_B", "RSV"], turnaroundMinutes: [240, 1440] },
    { code: "MOCK-COVPCR", name: "SARS-CoV-2 RNA PCR", method: "pcr", pathogenIds: ["COVID19"], turnaroundMinutes: [180, 1440] }
];

// Simplified test accuracy: rapid antigen tests miss more true infections than PCR.
const TEST_ACCURACY = {
    rapid: { sensitivity: 0.8, specificity: 0.99 },
    pcr: { sensitivity: 0.97, specificity: 0.998 }
};

// Probability that a tested episode is truly infected, by week since periodStart:
// base + peak * Gaussian(week; peakWeek, width).
// Shapes are illustrative (summer COVID wave, autumn RSV, early-winter flu),
// not epidemiological estimates.
const SEASONAL_CURVES = {
    COVID19: { base: 0.03, peak: 0.22, peakWeek: 9, width: 3 },
    FLU_A: { base: 0.02, peak: 0.28, peakWeek: 25, width: 3.5 },
    FLU_B: { base: 0.01, peak: 0.06, peakWeek: 24, width: 4 },
    RSV: { base: 0.01, peak: 0.1, peakWeek: 17, width: 3 }
};

// Children get RSV and influenza more often in this model.
const PEDIATRIC_MULTIPLIER = { COVID19: 1, FLU_A: 1.3, FLU_B: 1.3, RSV: 3 };

const VISIT_TYPE_WEIGHTS = { inpatient: 65, emergency: 27, outpatient: 8 };
const OUTPATIENT_DEPARTMENT_WEIGHTS = { MED: 60, PED: 30, SURG: 10 };
const EMERGENCY_CAMPUS_WEIGHTS = { MAIN: 80, BRANCH: 20 };
const EMERGENCY_CHILD_RATE = 0.15;
const SEVERE_CASE_RATE = { MICU: 0.35, default: 0.03 };
const SEVERE_PATHOGENS = new Set(["COVID19", "FLU_A"]);
const MAX_LENGTH_OF_STAY_BEFORE_TEST_DAYS = 10;

// ---------------------------------------------------------------------------
// Random helpers (deterministic: seeded mulberry32)
// ---------------------------------------------------------------------------

function createRandom(seed) {
    let state = seed >>> 0;

    const next = () => {
        state = (state + 0x6d2b79f5) >>> 0;
        let t = state;
        t = Math.imul(t ^ (t >>> 15), t | 1);
        t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
        return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };

    const int = (min, max) => min + Math.floor(next() * (max - min + 1));
    const chance = (probability) => next() < probability;

    const weighted = (weights) => {
        const entries = Object.entries(weights);
        const total = entries.reduce((sum, [, weight]) => sum + weight, 0);
        let roll = next() * total;
        for (const [key, weight] of entries) {
            roll -= weight;
            if (roll < 0) return key;
        }
        return entries[entries.length - 1][0];
    };

    return { next, int, chance, weighted };
}

// ---------------------------------------------------------------------------
// Date helpers. Times are kept as "local wall-clock" milliseconds and printed
// with the configured UTC offset, so the output never depends on the machine's
// timezone.
// ---------------------------------------------------------------------------

const parseLocalDate = (isoDate) => Date.parse(`${isoDate}T00:00:00Z`);
const formatDate = (ms) => new Date(ms).toISOString().slice(0, 10);
const formatDateTime = (ms) => `${new Date(ms).toISOString().slice(0, 19)}${CONFIG.utcOffset}`;

// ---------------------------------------------------------------------------
// Simulation
// ---------------------------------------------------------------------------

function infectionProbability(pathogenId, week, isChild) {
    const { base, peak, peakWeek, width } = SEASONAL_CURVES[pathogenId];
    const seasonal = base + peak * Math.exp(-0.5 * ((week - peakWeek) / width) ** 2);
    return Math.min(seasonal * (isChild ? PEDIATRIC_MULTIPLIER[pathogenId] : 1), 0.9);
}

function weeklyEpisodeCount(random, week) {
    const activity = PATHOGENS.reduce(
        (sum, { id }) => sum + infectionProbability(id, week, false) - SEASONAL_CURVES[id].base,
        0
    );
    const jitter = 0.8 + random.next() * 0.4;
    return Math.round(CONFIG.baseEpisodesPerWeek * (1 + 4 * activity) * jitter);
}

function drawAge(random, isChild) {
    if (isChild) {
        return random.chance(0.6) ? random.int(0, 5) : random.int(6, 17);
    }
    const band = random.weighted({ "18-49": 20, "50-64": 20, "65-79": 35, "80-95": 25 });
    const [min, max] = band.split("-").map(Number);
    return random.int(min, max);
}

function drawPlacement(random) {
    const visitType = random.weighted(VISIT_TYPE_WEIGHTS);

    if (visitType === "inpatient") {
        const wardId = random.weighted(Object.fromEntries(WARDS.map((w) => [w.id, w.admissionWeight])));
        const ward = WARDS.find((w) => w.id === wardId);
        return {
            visitType,
            campusId: ward.campusId,
            departmentId: ward.departmentId,
            wardId,
            isChild: ward.departmentId === "PED"
        };
    }

    if (visitType === "emergency") {
        return {
            visitType,
            campusId: random.weighted(EMERGENCY_CAMPUS_WEIGHTS),
            departmentId: "ER",
            wardId: null,
            isChild: random.chance(EMERGENCY_CHILD_RATE)
        };
    }

    const departmentId = random.weighted(OUTPATIENT_DEPARTMENT_WEIGHTS);
    return { visitType, campusId: "MAIN", departmentId, wardId: null, isChild: departmentId === "PED" };
}

// Which tests are ordered for one sampling event. Always at least one.
function drawTestPanel(random, placement) {
    const isIcu = placement.wardId === "MICU";
    const panel = [];
    if (random.chance(0.75)) panel.push("MOCK-FLUAG");
    if (random.chance(0.7)) panel.push("MOCK-COVAG");
    if (random.chance(isIcu ? 0.7 : 0.25)) panel.push("MOCK-RESPPCR");
    if (random.chance(isIcu ? 0.4 : 0.08)) panel.push("MOCK-COVPCR");
    return panel.length > 0 ? panel : ["MOCK-COVAG"];
}

function drawCollectionTime(random, dayMs, visitType) {
    // Emergency samples arrive around the clock; wards sample mostly in daytime.
    const hour = visitType === "emergency" ? random.int(0, 23) : random.int(6, 20);
    return dayMs + hour * 60 * MINUTE_MS + random.int(0, 59) * MINUTE_MS;
}

function testResult(random, method, infected) {
    const { sensitivity, specificity } = TEST_ACCURACY[method];
    const positive = infected ? random.chance(sensitivity) : !random.chance(specificity);
    return positive ? "Positive" : "Negative";
}

export function generateMockInfections(config = CONFIG) {
    const random = createRandom(config.seed);
    const startMs = parseLocalDate(config.periodStart);
    const endMs = parseLocalDate(config.periodEnd) + DAY_MS - 1;
    const testsByCode = Object.fromEntries(LAB_TESTS.map((t) => [t.code, t]));

    const labResults = [];
    const severeCases = [];
    let patientSeq = 0;
    let orderSeq = 0;
    let resultSeq = 0;

    const pad = (n, width) => String(n).padStart(width, "0");

    const recordSampling = (episode, collectedMs) => {
        for (const code of drawTestPanel(random, episode.placement)) {
            const test = testsByCode[code];
            const [minTat, maxTat] = test.turnaroundMinutes;
            const reportedMs = collectedMs + random.int(minTat, maxTat) * MINUTE_MS;
            const orderId = `MOCK-O${pad(++orderSeq, 6)}`;

            for (const pathogenId of test.pathogenIds) {
                labResults.push({
                    resultId: `MOCK-R${pad(++resultSeq, 6)}`,
                    orderId,
                    patientId: episode.patientId,
                    age: episode.age,
                    sex: episode.sex,
                    visitType: episode.placement.visitType,
                    campusId: episode.placement.campusId,
                    departmentId: episode.placement.departmentId,
                    wardId: episode.placement.wardId,
                    admissionDate: episode.admissionDate,
                    testCode: code,
                    method: test.method,
                    pathogenId,
                    result: testResult(random, test.method, episode.infections.has(pathogenId)),
                    collectedAt: formatDateTime(collectedMs),
                    reportedAt: formatDateTime(reportedMs)
                });
            }
        }
    };

    for (let week = 0; startMs + week * 7 * DAY_MS <= endMs; week++) {
        const weekStartMs = startMs + week * 7 * DAY_MS;
        const episodes = weeklyEpisodeCount(random, week);

        for (let i = 0; i < episodes; i++) {
            const dayMs = weekStartMs + random.int(0, 6) * DAY_MS;
            if (dayMs > endMs) continue;

            const placement = drawPlacement(random);
            const collectedMs = drawCollectionTime(random, dayMs, placement.visitType);
            const infections = new Set(
                PATHOGENS.map((p) => p.id).filter((id) =>
                    random.chance(infectionProbability(id, week, placement.isChild))
                )
            );
            const admissionDate = placement.visitType === "inpatient"
                ? formatDate(dayMs - random.int(0, MAX_LENGTH_OF_STAY_BEFORE_TEST_DAYS) * DAY_MS)
                : null;

            const episode = {
                patientId: `MOCK-P${pad(++patientSeq, 5)}`,
                age: drawAge(random, placement.isChild),
                sex: random.chance(0.6) ? "M" : "F",
                placement,
                admissionDate,
                infections
            };

            recordSampling(episode, collectedMs);

            if (placement.visitType === "inpatient" && random.chance(config.followUpTestRate)) {
                const followUpMs = collectedMs + random.int(2, 7) * DAY_MS;
                if (followUpMs <= endMs) recordSampling(episode, followUpMs);
            }

            const severityRate = SEVERE_CASE_RATE[placement.wardId] ?? SEVERE_CASE_RATE.default;
            const severePathogen = [...infections].find((id) => SEVERE_PATHOGENS.has(id));
            if (placement.visitType === "inpatient" && severePathogen && random.chance(severityRate)) {
                const reportMs = dayMs + random.int(1, 5) * DAY_MS;
                severeCases.push({
                    caseId: `MOCK-S${pad(severeCases.length + 1, 4)}`,
                    patientId: episode.patientId,
                    pathogenId: severePathogen,
                    departmentId: placement.departmentId,
                    wardId: placement.wardId,
                    reportDate: formatDate(reportMs),
                    // Cases reported in the last week are still being reviewed.
                    status: reportMs > endMs - 7 * DAY_MS ? "under_review" : "reported"
                });
            }
        }
    }

    labResults.sort((a, b) => a.collectedAt.localeCompare(b.collectedAt) || a.resultId.localeCompare(b.resultId));

    return {
        meta: {
            description: "Synthetic respiratory-infection lab results for learning. Not real patient data.",
            seed: config.seed,
            periodStart: config.periodStart,
            periodEnd: config.periodEnd,
            utcOffset: config.utcOffset,
            generator: "scripts/generate-mock-infections.js"
        },
        campuses: CAMPUSES,
        departments: DEPARTMENTS,
        wards: WARDS.map(({ admissionWeight, ...ward }) => ward),
        visitTypes: VISIT_TYPES,
        pathogens: PATHOGENS,
        testMethods: TEST_METHODS,
        labTests: LAB_TESTS.map(({ turnaroundMinutes, ...test }) => test),
        labResults,
        severeCases
    };
}

// ---------------------------------------------------------------------------
// Validation: referential integrity and basic business rules.
// Returns a list of problems (empty = valid) so callers decide how to fail.
// ---------------------------------------------------------------------------

export function validateMockInfections(dataset) {
    const problems = [];
    const ids = (list, key = "id") => new Set(list.map((item) => item[key]));
    const wardsById = Object.fromEntries(dataset.wards.map((w) => [w.id, w]));
    const testsByCode = Object.fromEntries(dataset.labTests.map((t) => [t.code, t]));
    const campusIds = ids(dataset.campuses);
    const departmentIds = ids(dataset.departments);
    const visitTypeIds = ids(dataset.visitTypes);
    const pathogenIds = ids(dataset.pathogens);
    const periodStart = dataset.meta.periodStart;
    const periodEnd = dataset.meta.periodEnd;
    const seenResultIds = new Set();

    for (const r of dataset.labResults) {
        const where = `labResults ${r.resultId}`;
        const test = testsByCode[r.testCode];

        if (seenResultIds.has(r.resultId)) problems.push(`${where}: duplicate resultId`);
        seenResultIds.add(r.resultId);

        if (!campusIds.has(r.campusId)) problems.push(`${where}: unknown campusId ${r.campusId}`);
        if (!departmentIds.has(r.departmentId)) problems.push(`${where}: unknown departmentId ${r.departmentId}`);
        if (!visitTypeIds.has(r.visitType)) problems.push(`${where}: unknown visitType ${r.visitType}`);
        if (!pathogenIds.has(r.pathogenId)) problems.push(`${where}: unknown pathogenId ${r.pathogenId}`);
        if (!test) problems.push(`${where}: unknown testCode ${r.testCode}`);
        else {
            if (test.method !== r.method) problems.push(`${where}: method does not match test`);
            if (!test.pathogenIds.includes(r.pathogenId)) problems.push(`${where}: pathogen not covered by test`);
        }

        if (r.result !== "Positive" && r.result !== "Negative") problems.push(`${where}: invalid result ${r.result}`);
        if (r.age < 0 || r.age > 120) problems.push(`${where}: invalid age ${r.age}`);
        if (r.sex !== "M" && r.sex !== "F") problems.push(`${where}: invalid sex ${r.sex}`);

        const collectedDate = r.collectedAt.slice(0, 10);
        if (collectedDate < periodStart || collectedDate > periodEnd) problems.push(`${where}: collectedAt outside period`);
        if (Date.parse(r.reportedAt) <= Date.parse(r.collectedAt)) problems.push(`${where}: reportedAt not after collectedAt`);

        if (r.visitType === "inpatient") {
            const ward = wardsById[r.wardId];
            if (!ward) problems.push(`${where}: inpatient without valid wardId`);
            else if (ward.departmentId !== r.departmentId || ward.campusId !== r.campusId) {
                problems.push(`${where}: ward ${r.wardId} does not belong to ${r.departmentId}/${r.campusId}`);
            }
            if (!r.admissionDate || r.admissionDate > collectedDate) problems.push(`${where}: invalid admissionDate`);
        } else if (r.wardId !== null || r.admissionDate !== null) {
            problems.push(`${where}: non-inpatient must not have wardId/admissionDate`);
        }
    }

    const patientIds = ids(dataset.labResults, "patientId");
    for (const c of dataset.severeCases) {
        if (!patientIds.has(c.patientId)) problems.push(`severeCases ${c.caseId}: unknown patientId`);
        if (!wardsById[c.wardId]) problems.push(`severeCases ${c.caseId}: unknown wardId`);
    }

    return problems;
}

// ---------------------------------------------------------------------------
// Output: one record per line keeps the file readable and git diffs small.
// ---------------------------------------------------------------------------

export function toJson(dataset) {
    const entries = Object.entries(dataset);
    const lines = ["{"];
    entries.forEach(([key, value], index) => {
        const comma = index < entries.length - 1 ? "," : "";
        if (Array.isArray(value)) {
            lines.push(`  ${JSON.stringify(key)}: [`);
            value.forEach((item, i) => lines.push(`    ${JSON.stringify(item)}${i < value.length - 1 ? "," : ""}`));
            lines.push(`  ]${comma}`);
        } else {
            lines.push(`  ${JSON.stringify(key)}: ${JSON.stringify(value)}${comma}`);
        }
    });
    lines.push("}");
    return `${lines.join("\n")}\n`;
}

function printMonthlySummary(dataset) {
    const summary = {};
    for (const r of dataset.labResults) {
        const month = r.collectedAt.slice(0, 7);
        summary[month] ??= Object.fromEntries(dataset.pathogens.map((p) => [p.id, "0/0"]));
        const [positive, total] = summary[month][r.pathogenId].split("/").map(Number);
        summary[month][r.pathogenId] = `${positive + (r.result === "Positive" ? 1 : 0)}/${total + 1}`;
    }
    console.log("[mock-infections] positive/tested by month:");
    console.table(summary);
}

function main() {
    const outputPath = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../data/mockInfections.json");
    console.log(`[mock-infections] generating ${CONFIG.periodStart}..${CONFIG.periodEnd} (seed ${CONFIG.seed})`);

    const dataset = generateMockInfections();
    const problems = validateMockInfections(dataset);
    if (problems.length > 0) {
        console.error(`[mock-infections] validation failed with ${problems.length} problem(s):`);
        problems.slice(0, 20).forEach((p) => console.error(`  - ${p}`));
        process.exit(1);
    }

    writeFileSync(outputPath, toJson(dataset));
    console.log(
        `[mock-infections] wrote ${dataset.labResults.length} lab results, ` +
        `${new Set(dataset.labResults.map((r) => r.patientId)).size} patients, ` +
        `${dataset.severeCases.length} severe cases → ${path.relative(process.cwd(), outputPath)}`
    );
    printMonthlySummary(dataset);
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
    main();
}
