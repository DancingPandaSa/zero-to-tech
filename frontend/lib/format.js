// Display formatting for statistics (presentation only).
// Same rules as AnimatedNumber: en-US grouping and a fixed number of decimals.
// null or undefined means "no data" and is shown as an em dash, never as 0.
export function formatNumber(value, decimals = 0, suffix = "") {
    if (value === null || value === undefined) return "—";
    return value.toLocaleString("en-US", { minimumFractionDigits: decimals, maximumFractionDigits: decimals }) + suffix;
}
