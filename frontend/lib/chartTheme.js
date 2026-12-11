// Virus Tracker chart colours. SVG presentation attributes need literal colours (so the chart also
// renders without the stylesheet), so the values are copied here from the --gl-* tokens in
// css/tokens.css. tests/scientific-design.test.js fails if any value drifts from its token.
export const virusTrackerChart = {
    covid: "#5289D8",        // --gl-color-covid
    flu: "#B87A3D",          // --gl-color-influenza-line
    positive: "#20242C",     // --gl-color-text
    tests: "#C9D3DE",        // --gl-color-tests
    surface: "#FFFFFF",      // --gl-color-surface
    guide: "#6B707B",        // --gl-color-text-secondary (selection crosshair)
    border: "#8A8F99",       // --gl-color-input-border (tooltip outline)
    text: "#20242C"          // --gl-color-text
};

// Influenza is dashed so the two positivity series differ by more than hue.
export const virusTrackerDashes = { covid: undefined, flu: "6 4" };

export const chartTokenMap = {
    covid: "--gl-color-covid", flu: "--gl-color-influenza-line", positive: "--gl-color-text",
    tests: "--gl-color-tests", surface: "--gl-color-surface", guide: "--gl-color-text-secondary",
    border: "--gl-color-input-border", text: "--gl-color-text"
};
