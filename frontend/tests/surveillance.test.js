import { test } from "node:test";
import assert from "node:assert/strict";
import { chartPath, chartValue, comparisonText, formatCount } from "../lib/surveillance.js";

const point = (date, count, observed = 0, average = null) => ({ date,
    metrics: [{ metric_id: "fever", count, observed_count: observed }],
    rolling_averages: [{ metric_id: "fever", value: average }] });

test("trend paths preserve true zero and break at unavailable counts", () => {
    const points = [point("a", 0), point("b", 2), point("c", null, 9), point("d", 4)];
    assert.equal(chartPath(points, "fever", false, (i) => i * 10, (n) => n), "M0,0 L10,2  M30,4");
    assert.equal(chartValue(points[2], "fever"), null); // Observed 9 must not become a complete count.
    assert.equal(formatCount(0), "0");
    assert.equal(formatCount(null), "Unavailable");
});

test("rolling display uses backend averages and keeps missing values disconnected", () => {
    const points = [point("a", 10, 10, 1.5), point("b", 7, 7), point("c", 2, 2, 0)];
    assert.equal(chartPath(points, "fever", true, (i) => i, (n) => n), "M0,1.5  M2,0");
});

test("previous-day labels handle missing comparisons, zero baseline and negative changes", () => {
    assert.match(comparisonText({ status: "unavailable" }), /unavailable/);
    assert.equal(comparisonText({ status: "zero_baseline", delta: 2 }), "+2 vs previous day · no percentage baseline");
    assert.equal(comparisonText({ status: "available", delta: -1, percent_change: -50 }), "-1 vs previous day (-50.0%)");
});

test("surveillance API encodes query lists, shares in-flight calls and preserves errors", async (t) => {
    const previous = process.env.NEXT_PUBLIC_API_URL;
    process.env.NEXT_PUBLIC_API_URL = "http://api.test";
    const api = await import("../lib/api.js?surveillance-test");
    if (previous === undefined) delete process.env.NEXT_PUBLIC_API_URL;
    else process.env.NEXT_PUBLIC_API_URL = previous;
    const encoded = api.surveillanceQuery({ symptom: ["fever", "cough"], as_of: "2026-06-05T06:33:00+08:00", visit_type: "", rolling_window: 7 });
    const parameters = new URLSearchParams(encoded);
    assert.deepEqual(parameters.getAll("symptom"), ["fever", "cough"]);
    assert.equal(parameters.get("as_of"), "2026-06-05T06:33:00+08:00");
    assert.ok(!parameters.has("visit_type"));
    const calls = [];
    t.mock.method(globalThis, "fetch", async (url, options) => {
        calls.push([String(url), options]);
        return { ok: true, json: async () => ({ data: { source: new URL(url).pathname } }) };
    });
    const first = api.getSurveillanceDashboard({ start_date: "2026-06-01" });
    const replay = api.getSurveillanceDashboard({ start_date: "2026-06-01" });
    assert.equal(first, replay);
    const response = await first;
    assert.equal(calls.length, 3);
    assert.equal(response.summary.data.source, "/api/surveillance/summary");
    assert.ok(calls.every(([url, options]) => url.startsWith("http://api.test/") && options.headers["X-Request-ID"]));
    await api.getSurveillanceDashboard({ start_date: "2026-06-01" });
    assert.equal(calls.length, 6); // Completed data is not cached forever.
    globalThis.fetch.mock.mockImplementation(async () => ({ ok: false, status: 422,
        headers: new Headers({ "X-Request-ID": "error-example" }),
        json: async () => ({ error: { message: "Invalid range", code: "INVALID_REQUEST", request_id: "error-example" } }) }));
    await assert.rejects(api.getSurveillanceSummary(), (error) => error.requestId === "error-example" && error.code === "INVALID_REQUEST");
});

test("shared chart windows default to the latest 30 API dates and clamp preset boundaries", async () => {
    const { latestWindow, clampWindow } = await import("../lib/surveillance.js");
    const points = Array.from({ length: 183 }, (_, index) => ({ date: index }));
    assert.deepEqual(latestWindow(points), { start: 153, end: 182 });
    for (const days of [7, 14, 30, 90]) {
        const window = latestWindow(points, days);
        assert.equal(points.slice(window.start, window.end + 1).length, days);
    }
    assert.deepEqual(latestWindow(points, null), { start: 0, end: 182 });
    assert.deepEqual(latestWindow(points.slice(0, 3), 30), { start: 0, end: 2 });
    assert.deepEqual(clampWindow({ start: 99, end: 12 }, 20), { start: 12, end: 12 });
    assert.deepEqual(clampWindow({ start: -2, end: 99 }, 20), { start: 0, end: 19 });
    assert.deepEqual(clampWindow({ start: 0, end: 0 }, 0), { start: 0, end: 0 });
});

test("zooming only slices API evidence and retains missing-day gaps and original values", async () => {
    const { latestWindow } = await import("../lib/surveillance.js");
    const points = [point("a", 9, 9, 3), point("b", 0, 0, 1), point("c", null, 7), point("d", 2, 2, 1.5)];
    const original = structuredClone(points);
    const window = latestWindow(points, 3);
    const visible = points.slice(window.start, window.end + 1);
    assert.equal(visible[1], points[2]);
    assert.equal(chartPath(visible, "fever", true, (i) => i, (n) => n), "M0,1  M2,1.5");
    assert.deepEqual(points, original);
});
