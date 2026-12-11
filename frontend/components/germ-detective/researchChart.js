// Pure helpers for the Research notes charts (no React, so they can be unit-tested).

// Position of a value on a track, as a CSS percentage clamped to 0–100.
export function toPercent(value, [min, max]) {
    if (max <= min) throw new Error("toPercent: empty domain");
    const ratio = (value - min) / (max - min);
    return Math.min(100, Math.max(0, ratio * 100));
}

// 0.0479 → "4.8%"; one decimal is enough for rates read off a chart.
export function formatRate(value) {
    return `${(value * 100).toFixed(1)}%`;
}

// One row per score band: what the model said vs. how many really tested positive.
export function calibrationRows(bins) {
    return bins.map((bin) => ({
        key: bin.bin.join("-"),
        band: `${bin.bin[0].toFixed(1)}–${bin.bin[1].toFixed(1)}`,
        n: bin.n,
        score: bin.mean_score,
        observed: bin.observed_positive_rate,
        gap: bin.observed_positive_rate / bin.mean_score
    }));
}

// Stack dots that would overlap: values within `step` of the previous dot in a column share
// that column and move up one level. Input order does not matter; output is sorted.
export function stackDots(values, step) {
    const sorted = [...values].sort((a, b) => a - b);
    const dots = [];
    let columnStart = null;
    let level = 0;
    for (const value of sorted) {
        if (columnStart !== null && value - columnStart < step) {
            level += 1;
        } else {
            columnStart = value;
            level = 0;
        }
        dots.push({ value, level, x: columnStart });
    }
    return dots;
}
