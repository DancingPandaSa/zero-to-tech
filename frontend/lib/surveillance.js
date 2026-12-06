// Presentation only. Counts, deduplication and rolling averages come from the API.
export const symptomSeries = [
    { id: "fever", label: "Fever", color: "var(--color-symptom-fever)", dash: undefined },
    { id: "cough", label: "Cough", color: "var(--color-symptom-cough)", dash: "9 4" },
    { id: "sore_throat", label: "Sore throat", color: "var(--color-symptom-throat)", dash: "3 4" },
    { id: "runny_nose", label: "Runny nose", color: "var(--color-symptom-nose)", dash: "12 4" },
    { id: "headache", label: "Headache", color: "var(--color-symptom-headache)", dash: "8 3 2 3" },
    { id: "fatigue", label: "Fatigue", color: "var(--color-symptom-fatigue)", dash: "14 4 3 4" },
    { id: "shortness_of_breath", label: "Shortness of breath", color: "var(--color-symptom-breath)", dash: "5 3" }
];
export const laboratorySeries = [
    { id: "COVID19", label: "COVID-19", color: "var(--color-covid-line)" },
    { id: "FLU_A", label: "Influenza A", color: "var(--color-influenza-line)", dash: "10 5" },
    { id: "FLU_B", label: "Influenza B", color: "var(--color-influenza-b-line)", dash: "3 5" }
];

export const metricAt = (point, id) => point.metrics.find((metric) => metric.metric_id === id);
export function chartValue(point, id, rolling = false) {
    return rolling ? point.rolling_averages.find((metric) => metric.metric_id === id)?.value ?? null
        : metricAt(point, id)?.count ?? null;
}
export function chartPath(points, id, rolling, x, y) {
    let connected = false;
    return points.map((point, index) => {
        const value = chartValue(point, id, rolling);
        if (value === null) { connected = false; return ""; }
        const command = connected ? "L" : "M";
        connected = true;
        return `${command}${x(index)},${y(value)}`;
    }).join(" ");
}
export const formatCount = (value) => value === null || value === undefined ? "Unavailable" : value.toLocaleString("en-US", { maximumFractionDigits: 2 });
export function comparisonText(previous) {
    if (!previous || previous.status === "unavailable") return "Previous-day comparison unavailable";
    const delta = previous.delta > 0 ? `+${previous.delta}` : String(previous.delta);
    return previous.status === "zero_baseline" ? `${delta} vs previous day · no percentage baseline`
        : `${delta} vs previous day (${previous.percent_change.toFixed(1)}%)`;
}

// Chart windows use ordered API dates; no patient counts are calculated here.
export function latestWindow(points, days = 30) {
    const end = Math.max(0, points.length - 1);
    return { start: days === null ? 0 : Math.max(0, end - days + 1), end };
}
export function clampWindow(window, length) {
    const end = Math.max(0, Math.min(length - 1, window.end));
    return { start: Math.max(0, Math.min(end, window.start)), end };
}
