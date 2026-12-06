// Presentation only: no statistical methods, classification or parameter fitting.
export function researchNumber(value) {
    return value === null || value === undefined ? "N/A" : typeof value === "number" ? Number.isInteger(value) ? String(value) : value.toFixed(4) : String(value);
}
export function researchFraction(metric) {
    if (!metric) return "N/A";
    return `${researchNumber(metric.numerator)} / ${researchNumber(metric.denominator)}${metric.value === null ? " · N/A" : ` · ${(100 * metric.value).toFixed(1)}%`}`;
}
export function researchPath(values, x, y) {
    let connected = false;
    return values.map((value, index) => {
        if (value === null || value === undefined) { connected = false; return ""; }
        const command = connected ? "L" : "M";
        connected = true;
        return `${command}${x(index)},${y(value)}`;
    }).join(" ");
}
