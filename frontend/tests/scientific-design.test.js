// Visual Pilot Stage 1 (Scientific Minimalism): tokens, colour checks, CSS scoping and the
// Virus Tracker figures. The colour maths mirrors the design-phase validator: WCAG 2.x contrast,
// Machado et al. (2009) colour-vision-deficiency simulation at full severity, OKLab distance x100.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { virusTrackerChart, virusTrackerDashes, chartTokenMap } from "../lib/chartTheme.js";
import { formatNumber } from "../lib/format.js";
import { summarizePathogenGroups } from "../lib/pathogenSummary.js";
import { summarizeInfections } from "../lib/infectionStatistics.js";
import { siteData } from "../data/siteData.js";
import { ICONS } from "../components/icons.js";

const read = (path) => readFileSync(new URL(path, import.meta.url), "utf8");
const dataset = JSON.parse(read("../data/mockInfections.json"));

// ----- token helpers -----

const tokensCss = read("../css/tokens.css");
const declared = Object.fromEntries([...tokensCss.matchAll(/(--[\w-]+):\s*([^;]+);/g)].map((m) => [m[1], m[2].trim()]));
function token(name) {
    const value = declared[name];
    assert.ok(value !== undefined, `token ${name} is declared`);
    const ref = value.match(/^var\((--[\w-]+)\)$/);
    return ref ? token(ref[1]) : value;
}

// ----- colour helpers -----

const hexToRgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255);
const toLinear = (c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
const luminance = (hex) => { const [r, g, b] = hexToRgb(hex).map(toLinear); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
function contrast(a, b) {
    const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
    return (hi + 0.05) / (lo + 0.05);
}
const MACHADO = {
    protan: [[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]],
    deutan: [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]],
    tritan: [[1.255528, -0.076749, -0.178779], [-0.078411, 0.930809, 0.147602], [0.004733, 0.691367, 0.303900]]
};
function oklab([r, g, b]) {
    const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b);
    const m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b);
    const s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
    return [0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
        1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
        0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s];
}
function deltaE(a, b, kind) {
    const simulate = (hex) => {
        const rgb = hexToRgb(hex).map(toLinear);
        if (!kind) return rgb;
        return MACHADO[kind].map((row) => Math.min(1, Math.max(0, row[0] * rgb[0] + row[1] * rgb[1] + row[2] * rgb[2])));
    };
    const [p, q] = [oklab(simulate(a)), oklab(simulate(b))];
    return Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]) * 100;
}

// ----- tokens -----

test("the scientific tokens are declared and do not replace the cartoon tokens", () => {
    for (const name of ["--gl-color-background", "--gl-color-surface", "--gl-color-text", "--gl-color-text-secondary",
        "--gl-color-accent", "--gl-color-divider", "--gl-color-grid", "--gl-color-input-border", "--gl-color-covid",
        "--gl-color-influenza-line", "--gl-color-influenza-b-line", "--gl-color-tests", "--gl-font-sans",
        "--gl-text-kpi", "--gl-space-5", "--gl-focus-ring", "--gl-touch-target"]) token(name);
    assert.equal(token("--gl-color-influenza-b-line"), "#7A4E9C");   // approved decision 2
    for (const legacy of ["--color-ink", "--color-covid-line", "--color-influenza-line", "--color-tests", "--font-heading"]) token(legacy);
});

test("chart colours equal their tokens", () => {
    for (const [key, name] of Object.entries(chartTokenMap)) {
        assert.equal(virusTrackerChart[key].toUpperCase(), token(name).toUpperCase(), `${key} = ${name}`);
    }
    assert.equal(virusTrackerDashes.covid, undefined);
    assert.ok(virusTrackerDashes.flu, "influenza is dashed, so the series differ by more than hue");
});

test("text and boundary colours meet WCAG contrast on their backgrounds", () => {
    const t = (name) => token(name);
    const text = [
        ["--gl-color-text", "--gl-color-background"], ["--gl-color-text", "--gl-color-surface"],
        ["--gl-color-text-secondary", "--gl-color-background"], ["--gl-color-text-secondary", "--gl-color-surface"],
        ["--gl-color-text-secondary", "--gl-color-subtle"], ["--gl-color-accent", "--gl-color-surface"],
        ["--gl-color-accent", "--gl-color-accent-tint"], ["--gl-color-text", "--gl-color-accent-tint"],
        ["--gl-color-surface", "--gl-color-accent"], ["--gl-color-alert", "--gl-color-alert-tint"],
        ["--gl-color-covid-text", "--gl-color-surface"], ["--gl-color-influenza-text", "--gl-color-surface"],
        ["--gl-color-text", "--gl-color-alert-tint"], ["--gl-color-text-secondary", "--gl-color-surface"]
    ];
    for (const [fg, bg] of text) assert.ok(contrast(t(fg), t(bg)) >= 4.5, `${fg} on ${bg}: ${contrast(t(fg), t(bg)).toFixed(2)}`);
    // Non-text (WCAG 1.4.11): input borders, focus ring, chart lines.
    const graphics = [
        ["--gl-color-input-border", "--gl-color-surface"], ["--gl-color-accent", "--gl-color-background"],
        ["--gl-color-covid", "--gl-color-surface"], ["--gl-color-influenza-line", "--gl-color-surface"],
        ["--gl-color-alert", "--gl-color-alert-tint"]
    ];
    // Test-count bars: the approved fill is decorative (below 3:1), the top edge carries the height.
    assert.ok(contrast(t("--gl-color-tests"), t("--gl-color-surface")) < 3, "fill alone would fail, so the edge is required");
    assert.ok(contrast(virusTrackerChart.border, t("--gl-color-surface")) >= 3, "bar top edge");
    for (const [fg, bg] of graphics) assert.ok(contrast(t(fg), t(bg)) >= 3, `${fg} on ${bg}: ${contrast(t(fg), t(bg)).toFixed(2)}`);
});

test("COVID-19 and influenza lines stay distinguishable with and without colour-vision deficiency", () => {
    const [covid, flu] = [virusTrackerChart.covid, virusTrackerChart.flu];
    assert.ok(deltaE(covid, flu) >= 15, `normal vision ΔE ${deltaE(covid, flu).toFixed(1)}`);
    for (const kind of Object.keys(MACHADO)) {
        assert.ok(deltaE(covid, flu, kind) >= 8, `${kind} ΔE ${deltaE(covid, flu, kind).toFixed(1)}`);
    }
});

test("Symptom Watch palettes keep every pair distinguishable (normal ≥ 15, simulated CVD ≥ 8)", () => {
    const groups = {
        symptoms: ["fever", "cough", "throat", "nose", "headache", "fatigue", "breath"].map((id) => token(`--gl-color-symptom-${id}`)),
        laboratory: ["--gl-color-covid", "--gl-color-influenza-line", "--gl-color-influenza-b-line"].map(token)
    };
    for (const [name, colors] of Object.entries(groups)) {
        for (let i = 0; i < colors.length; i++) for (let j = i + 1; j < colors.length; j++) {
            const [a, b] = [colors[i], colors[j]];
            assert.ok(deltaE(a, b) >= 15, `${name} ${a}/${b} normal ${deltaE(a, b).toFixed(1)}`);
            for (const kind of Object.keys(MACHADO)) assert.ok(deltaE(a, b, kind) >= 8, `${name} ${a}/${b} ${kind} ${deltaE(a, b, kind).toFixed(1)}`);
        }
    }
});

// ----- header and navigation data -----

test("site title is Germ Lab and every navigation item has a known icon and a unique route", () => {
    assert.equal(siteData.title, "Germ Lab");
    for (const item of siteData.navigation) assert.ok(ICONS[item.icon], `icon ${item.icon}`);
    const routes = siteData.navigation.map((item) => item.path);
    assert.equal(new Set(routes).size, routes.length);
    for (const name of ["menu", "close", "info", "alert", "loading"]) assert.ok(ICONS[name], name);
});

// ----- formatting and figures -----

test("formatNumber uses en-US grouping, fixed decimals, and never turns missing data into zero", () => {
    assert.equal(formatNumber(null), "—");
    assert.equal(formatNumber(undefined, 1, "%"), "—");
    assert.equal(formatNumber(0), "0");
    assert.equal(formatNumber(0, 1, "%"), "0.0%");
    assert.equal(formatNumber(1234), "1,234");
    assert.equal(formatNumber(17.2131, 1, "%"), "17.2%");
    assert.equal(formatNumber(1.0204, 1, "%"), "1.0%");
});

test("KPI figures for November 2026 equal the per-pathogen statistics", () => {
    const summary = summarizeInfections(dataset.labResults, "2026-11-01", "2026-11-30");
    const [covid, flu] = summarizePathogenGroups(summary.daily);
    assert.deepEqual([covid.positives, covid.total], [1, 98]);
    assert.deepEqual([flu.positives, flu.total], [42, 244]);
    assert.equal(formatNumber(covid.positivity, 1, "%"), "1.0%");
    assert.equal(formatNumber(flu.positivity, 1, "%"), "17.2%");
    assert.deepEqual([covid.dayCount, covid.startDate, covid.endDate], [30, "2026-11-01", "2026-11-30"]);
    // Cross-check against the statistics module's own per-pathogen totals (pooled counts, not averaged rates).
    const stat = (id) => summary.statistics.find((item) => item.id === id);
    assert.equal(covid.total, stat("COVID19").totalTests);
    assert.equal(flu.total, stat("FLU_A").totalTests + stat("FLU_B").totalTests);
    assert.equal(flu.positives, stat("FLU_A").positiveTests + stat("FLU_B").positiveTests);
});

test("a period with no tests has no positivity (null, shown as an em dash), not 0%", () => {
    const empty = [{ date: "2026-01-01", tests: { COVID19: 0, FLU_A: 0, FLU_B: 0 }, positives: { COVID19: 0, FLU_A: 0, FLU_B: 0 } }];
    for (const group of summarizePathogenGroups(empty)) {
        assert.equal(group.total, 0);
        assert.equal(group.positivity, null);
        assert.equal(formatNumber(group.positivity, 1, "%"), "—");
    }
});

// ----- CSS scoping: the pilot cannot restyle pages that have not been migrated -----

function selectors(css) {
    const withoutComments = css.replace(/\/\*[\s\S]*?\*\//g, "");
    const result = [];
    for (const match of withoutComments.matchAll(/([^{}]+)\{/g)) {
        const prelude = match[1].trim();
        if (prelude.startsWith("@")) continue;   // @media / @supports wrappers
        result.push(...prelude.split(/,(?![^()]*\))/).map((s) => s.trim()).filter(Boolean));   // top-level commas only, not inside :is()
    }
    return result;
}

test("every rule in scientific.css is a gl- class or inside .gl-scope", () => {
    for (const selector of selectors(read("../css/scientific.css"))) {
        assert.match(selector, /^(\.gl-|body:has\(\.gl-scope\))/, selector);
    }
});

test("page stylesheets are scoped to their page root", () => {
    const roots = { "../css/bi.css": "bi-dashboard", "../css/surveillance.css": "sw-dashboard", "../css/cohort-outcomes.css": "sw-dashboard",
        "../css/germ-detective.css": "germ-detective", "../css/research-lab.css": "research-lab",
        "../css/home.css": "home-page", "../css/map.css": "infection-map" };
    for (const [file, root] of Object.entries(roots)) {
        for (const selector of selectors(read(file))) assert.match(selector, new RegExp(`^\\.${root}\\b`), `${file}: ${selector}`);
    }
});

test("legacy series variables are re-pointed to the approved palette inside .gl-scope only", () => {
    const css = read("../css/scientific.css");
    const block = css.match(/\.gl-scope \{([^}]*--color-covid-line[^}]*)\}/)?.[1] ?? "";
    const remap = Object.fromEntries([...block.matchAll(/(--color-[\w-]+):\s*var\((--gl-[\w-]+)\)/g)].map((m) => [m[1], m[2]]));
    const expected = { "--color-covid-line": "#5289D8", "--color-influenza-line": "#B87A3D", "--color-influenza-b-line": "#7A4E9C",
        "--color-symptom-fever": "#870C62", "--color-symptom-cough": "#207582", "--color-symptom-throat": "#AC61CB",
        "--color-symptom-nose": "#2C3EA8", "--color-symptom-headache": "#664610", "--color-symptom-fatigue": "#03A14A",
        "--color-symptom-breath": "#20242C" };
    for (const [legacy, hex] of Object.entries(expected)) {
        assert.ok(remap[legacy], `${legacy} is re-pointed`);
        assert.equal(token(remap[legacy]).toUpperCase(), hex, legacy);
    }
    // The global (unscoped) values stay as they were, so Research Lab is unaffected.
    assert.equal(token("--color-influenza-b-line"), "#9F4F16");
    assert.equal(token("--color-covid-line"), "#2b6e3f");
});

test("StatePanel has one appearance, its rules stay scoped to .state-panel, and the cartoon parts are gone", () => {
    const css = read("../css/state-panel.css");
    for (const selector of selectors(css)) assert.match(selector, /^\.state-panel\b/, selector);
    assert.doesNotMatch(css, /--color-|--font-heading|dashed/);
    const panel = read("../components/StatePanel.jsx");
    assert.doesNotMatch(panel, /Mascots|Detective|appearance/);
    for (const file of ["Mascots.jsx", "PageHeading.jsx", "research/ResearchMascot.jsx"]) {
        assert.throws(() => read(`../components/${file}`), /ENOENT/, file);
    }
});

// Screen-reader pass (docs/design/screen-reader-pass): regressions for the fixed findings.
test("every data table on the migrated pages has a caption", () => {
    for (const file of ["../components/InfectionTrends.jsx", "../components/surveillance/SurveillanceTrend.jsx",
        "../components/surveillance/SymptomDistribution.jsx", "../components/surveillance/CohortSummary.jsx",
        "../components/surveillance/CohortOutcomeTable.jsx", "../components/germ-detective/ResearchNotes.jsx",
        "../components/BIDashboard.jsx", "../components/research/Shared.jsx"]) {
        const source = read(file);
        assert.equal((source.match(/<caption\b/g) ?? []).length, (source.match(/<table\b/g) ?? []).length, file);
    }
});

test("labelled containers on the migrated pages have a role (aria-label is ignored without one)", () => {
    for (const file of ["../components/surveillance/SurveillanceDashboard.jsx", "../components/surveillance/CohortVisualization.jsx",
        "../components/germ-detective/ResearchNotes.jsx", "../components/research/TimeMachine.jsx", "../components/research/Shared.jsx"]) {
        for (const [tag] of read(file).matchAll(/<div\b[^>]*\baria-label=[^>]*>/g)) assert.match(tag, /\brole=/, `${file}: ${tag.slice(0, 80)}`);
    }
});

test("Sankey nodes and flows are not named twice (no <title> beside aria-label)", () => {
    assert.doesNotMatch(read("../components/surveillance/CohortSankey.jsx"), /<title>/);
});

// Visual Pilot Stage 4: the Research Lab paper layout.
test("research paper has seven sections and takes definitions, limitations and provenance from the API", async () => {
    const { paperSections, tabCopy } = await import("../components/research/copy.js");
    assert.deepEqual(paperSections.map(([, label]) => label),
        ["Abstract", "Methods", "Data provenance", "Results", "Definitions", "Reproducibility", "Limitations"]);
    assert.deepEqual(Object.keys(tabCopy), ["explorer", "baseline", "time-machine", "anomaly"]);
    const modules = { explorer: "surveillance", baseline: "baselines", "time-machine": "leadlag", anomaly: "anomalies" };
    for (const [tab, module] of Object.entries(modules)) assert.equal(tabCopy[tab].check, `python -m research.${module} --check`);
    const paper = read("../components/research/Paper.jsx");
    for (const field of ["m.definitions", "m.limitations", "metadata.provenance", "metadata.phase", "metadata.version"]) assert.ok(paper.includes(field), field);
});

// Visual Pilot Stage 5: home and Infection Map.
test("home lists every page once, in navigation order, and labels the map as example data", async () => {
    const { homeData } = await import("../data/pageData.js");
    const { siteData } = await import("../data/siteData.js");
    assert.deepEqual(homeData.rooms.map((room) => room.id), siteData.navigation.map((item) => item.id));
    for (const room of homeData.rooms) assert.ok(room.text.length > 0, room.id);
    assert.equal(homeData.rooms.find((room) => room.id === "map").status, "Example data");
    const home = read("../app/page.jsx");
    assert.doesNotMatch(home, /Mascots|PageHeading/);
    assert.doesNotMatch(read("../components/InfectionMap.jsx"), /\p{Extended_Pictographic}/u);
});

test("the Infection Map example is labelled hypothetical and never relies on colour alone", async () => {
    const { mapData } = await import("../data/pageData.js");
    const { WARD_STATUSES, wardMapExample } = await import("../data/wardMapExample.js");
    assert.match(mapData.meta, /Hypothetical/);
    assert.match(mapData.notice, /No real patients/);
    assert.deepEqual(wardMapExample.map((ward) => ward.id), ["emergency", "outpatient", "inpatient"]);
    const known = new Set(WARD_STATUSES.map((s) => s.id));
    for (const ward of wardMapExample) {
        for (const room of ward.rooms) for (const bed of room.beds) assert.ok(known.has(bed.status), bed.id);
    }
    // Every positive status has its own letter, so the tiles read without colour.
    const marks = WARD_STATUSES.filter((s) => s.id !== "empty").map((s) => s.mark);
    assert.equal(new Set(marks).size, marks.length);
    for (const mark of marks) assert.ok(mark.length > 0);
    const wardMap = read("../components/WardMap.jsx");
    assert.match(wardMap, /ward-visually-hidden/);
    assert.match(wardMap, /<table/);
});

test("wardCounts counts beds by status and rejects bad input", async () => {
    const { wardCounts } = await import("../lib/wardMap.js");
    const statuses = [{ id: "covid" }, { id: "negative" }, { id: "empty" }];
    const ward = { rooms: [{ beds: [{ id: "a", status: "covid" }, { id: "b", status: "empty" }] }, { beds: [{ id: "c", status: "negative" }] }] };
    assert.deepEqual(wardCounts(ward, statuses), { total: 3, occupied: 2, byStatus: { covid: 1, negative: 1, empty: 1 } });
    assert.deepEqual(wardCounts({ rooms: [] }, statuses), { total: 0, occupied: 0, byStatus: { covid: 0, negative: 0, empty: 0 } });
    assert.throws(() => wardCounts({ rooms: [{ beds: [{ id: "x", status: "measles" }] }] }, statuses), /unknown status "measles" for x/);
    assert.throws(() => wardCounts(null, statuses), /ward.rooms is required/);
});
