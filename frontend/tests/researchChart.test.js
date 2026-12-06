import { test } from "node:test";
import assert from "node:assert/strict";
import { calibrationRows, formatRate, stackDots, toPercent } from "../components/germ-detective/researchChart.js";

test("toPercent maps the domain and clamps outside values", () => {
    assert.equal(toPercent(0.5, [0, 1]), 50);
    assert.equal(toPercent(0.825, [0.7, 0.95]), 50);
    assert.equal(toPercent(-1, [0, 1]), 0);
    assert.equal(toPercent(2, [0, 1]), 100);
    assert.throws(() => toPercent(1, [1, 1]), /empty domain/);
});

test("formatRate shows one decimal percent", () => {
    assert.equal(formatRate(0.0479), "4.8%");
    assert.equal(formatRate(0.9714), "97.1%");
    assert.equal(formatRate(0), "0.0%");
});

test("calibrationRows keeps score and observed side by side", () => {
    const [row] = calibrationRows([{ bin: [0.2, 0.3], n: 1876, mean_score: 0.2255, observed_positive_rate: 0.7175 }]);
    assert.deepEqual({ ...row, gap: Number(row.gap.toFixed(2)) },
        { key: "0.2-0.3", band: "0.2–0.3", n: 1876, score: 0.2255, observed: 0.7175, gap: 3.18 });
    assert.deepEqual(calibrationRows([]), []);
});

test("stackDots stacks close values and starts a new column past the step", () => {
    const dots = stackDots([0.902, 0.758, 0.9, 0.899, 0.79], 0.005);
    assert.deepEqual(dots.map(({ value, level }) => [value, level]),
        [[0.758, 0], [0.79, 0], [0.899, 0], [0.9, 1], [0.902, 2]]);
    assert.equal(dots[4].x, 0.899);            // stacked dots share the column's position
    assert.deepEqual(stackDots([], 0.01), []);
});
