"use client";

import { useState } from "react";

// Series colours mirror css/tokens.css (--color-covid-line, --color-influenza-line, --color-ink,
// --color-tests). SVG presentation attributes are written as hex so the chart also renders
// without the stylesheet. Influenza is dashed so the two series differ by more than hue.
const colors = { covid: "#2b6e3f", flu: "#e8833a", positive: "#292722", tests: "#B6DCEB", ink: "#292722", surface: "#FFFDF7", guide: "#6B6458" };
const dashes = { covid: undefined, flu: "10 6" };
const shortDate = (date) => date.slice(5).replace("-", "/");
const rate = (positive, tests) => tests ? positive / tests * 100 : null;
const formatRate = (value) => value === null ? "— (no tests)" : `${value.toFixed(2)}%`;
const xAt = (i, length) => 72 + (i + 0.5) * 960 / length;
const yAt = (value, max) => 300 - value / max * 240;

// A missing denominator starts a new segment instead of connecting across the gap.
function linePath(values, max) {
    let connected = false;
    return values.map((value, i) => {
        if (value === null) { connected = false; return ""; }
        const command = connected ? "L" : "M";
        connected = true;
        return `${command}${xAt(i, values.length)},${yAt(value, max)}`;
    }).join(" ");
}

function Axes({ daily, max, percent = false }) {
    const step = Math.max(1, Math.ceil(daily.length / 7));
    return <g className="trend-axes">
        {[0, 1, 2, 3, 4].map((n) => <g key={n}>
            <line x1="72" x2="1032" y1={yAt(n * max / 4, max)} y2={yAt(n * max / 4, max)} />
            <text x="58" y={yAt(n * max / 4, max) + 5} textAnchor="end">{Math.round(n * max / 4)}{percent ? "%" : ""}</text>
        </g>)}
        {daily.map((day, i) => (i % step === 0 || i === daily.length - 1) &&
            <text key={day.date} x={xAt(i, daily.length)} y="330" textAnchor="middle">{shortDate(day.date)}</text>)}
    </g>;
}

export default function InfectionTrends({ daily }) {
    const [selected, setSelected] = useState(daily.length - 1);
    const [visible, setVisible] = useState({ covid: true, flu: true });
    const rows = daily.map((day) => {
        const tests = day.tests.COVID19 + day.tests.FLU_A + day.tests.FLU_B;
        const positives = day.positives.COVID19 + day.positives.FLU_A + day.positives.FLU_B;
        return { ...day, tests, positives,
            covid: rate(day.positives.COVID19, day.tests.COVID19),
            flu: rate(day.positives.FLU_A + day.positives.FLU_B, day.tests.FLU_A + day.tests.FLU_B) };
    });
    const selectedIndex = Math.max(0, Math.min(selected, rows.length - 1));
    const current = rows[selectedIndex];
    const selectFromSlider = (event) => setSelected(Number(event.currentTarget.value));
    const selectedX = xAt(selectedIndex, rows.length);
    const tooltipX = Math.max(76, Math.min(selectedX - 156, 712));
    const detail = (key) => {
        const tests = key === "covid" ? daily[selectedIndex].tests.COVID19
            : daily[selectedIndex].tests.FLU_A + daily[selectedIndex].tests.FLU_B;
        const positives = key === "covid" ? daily[selectedIndex].positives.COVID19
            : daily[selectedIndex].positives.FLU_A + daily[selectedIndex].positives.FLU_B;
        return `${formatRate(current[key])} · ${positives} positive / ${tests} tests`;
    };
    const maxTests = Math.max(4, Math.ceil(Math.max(...rows.map((day) => day.tests)) / 4) * 4);
    const maxRate = Math.max(20, Math.ceil(Math.max(...rows.flatMap((day) =>
        [visible.covid ? day.covid ?? 0 : 0, visible.flu ? day.flu ?? 0 : 0])) / 20) * 20);
    const barWidth = Math.min(62, 640 / rows.length);
    const pickDate = (event) => {
        const rect = event.currentTarget.getBoundingClientRect();
        const x = (event.clientX - rect.left) / rect.width * 1080;
        setSelected(Math.max(0, Math.min(rows.length - 1, Math.floor((x - 72) / 960 * rows.length))));
    };

    return <div className="infection-trends">
        <section className="trend-panel">
            <div className="trend-heading"><div><h3>Daily Testing Trends</h3><p>Test result items, not unique patients. COVID-19 and influenza A/B are counted separately.</p></div>
                <div className="trend-legend"><span><i className="legend-bar" aria-hidden="true" />Tests</span><span><i className="legend-line legend-line--positive" />Positive results</span></div></div>
            <div className="trend-chart-scroll"><svg className="trend-chart" viewBox="0 0 1080 350" role="img" aria-label="Daily test counts as bars and positive results as a line. Expand the table below for exact values.">
                                <Axes daily={rows} max={maxTests} />
                <line x1={selectedX} x2={selectedX} y1="60" y2="300" stroke={colors.guide} strokeDasharray="5 5" />
                {rows.map((day, i) => <g key={day.date}><title>{`${day.date}: ${day.tests} tests, ${day.positives} positive`}</title>
                    <rect x={xAt(i, rows.length) - barWidth / 2} y={yAt(day.tests, maxTests)} width={barWidth} height={300 - yAt(day.tests, maxTests)} rx="6" fill={colors.tests} stroke={colors.ink} strokeWidth="2" />
                    {rows.length <= 31 && <text className="bar-label" x={xAt(i, rows.length)} y={yAt(day.tests, maxTests) - 10} textAnchor="middle">{day.tests}</text>}
                </g>)}
                <path d={linePath(rows.map((day) => day.positives), maxTests)} fill="none" stroke={colors.positive} strokeWidth="3" />
                {rows.map((day, i) => <circle key={day.date} cx={xAt(i, rows.length)} cy={yAt(day.positives, maxTests)} r="4" fill={colors.surface} stroke={colors.positive} strokeWidth="2" />)}
            </svg></div>
            <p className="trend-test-selection" aria-live="polite">{current.date}: {current.tests} tests, {current.positives} positive</p>
            <details><summary>View daily testing data</summary><div className="daily-table-container" role="region" tabIndex={0} aria-label="Daily testing data"><table className="daily-table"><thead><tr><th scope="col">Date</th><th scope="col">Tests</th><th scope="col">Positive results</th></tr></thead><tbody>{rows.map((day) => <tr key={day.date}><th scope="row">{day.date}</th><td>{day.tests}</td><td>{day.positives}</td></tr>)}</tbody></table></div></details>
        </section>

        <section className="trend-panel">
            <div className="trend-heading"><div><h3>Positivity Rate Trends</h3></div><span className="trend-badge">Daily statistics</span></div>
            <p className="trend-formula">Positive results / total test result items for each pathogen</p>
            <div className="trend-toggles">{[["covid", "COVID-19"], ["flu", "Influenza (A+B)"]].map(([key, label]) => <label key={key} className="trend-toggle"><input type="checkbox" checked={visible[key]} onChange={() => setVisible((previous) => ({ ...previous, [key]: !previous[key] }))} /><i className={`legend-line legend-line--${key}`} aria-hidden="true" />{label}</label>)}</div>
            {!visible.covid && !visible.flu && <p role="status">Select at least one pathogen to display its trend.</p>}
            <div className="trend-chart-scroll"><svg className="trend-chart" viewBox="0 0 1080 350" role="img" aria-label="Daily positivity rate chart. Use the date slider below to view exact values." onPointerMove={pickDate}>
                <Axes daily={rows} max={maxRate} percent />
                <line x1={selectedX} x2={selectedX} y1="60" y2="300" stroke={colors.guide} strokeDasharray="5 5" />
                {["covid", "flu"].map((key) => visible[key] && <g key={key}>
                    <path d={linePath(rows.map((day) => day[key]), maxRate)} fill="none" stroke={colors[key]} strokeWidth="3.5" strokeDasharray={dashes[key]} strokeLinejoin="round" />
                    {rows.map((day, i) => day[key] !== null && <circle key={day.date} cx={xAt(i, rows.length)} cy={yAt(day[key], maxRate)} r={i === selectedIndex ? 6 : 2.5} fill={colors.surface} stroke={colors[key]} strokeWidth="2"><title>{`${day.date} ${key === "covid" ? "COVID-19" : "Influenza"}: ${formatRate(day[key])}`}</title></circle>)}
                </g>)}
                <g className="trend-tooltip" transform={`translate(${tooltipX}, 4)`} pointerEvents="none">
                    <rect x="4" y="4" width="316" height="88" rx="12" fill={colors.ink} /><rect width="316" height="88" rx="12" fill={colors.surface} stroke={colors.ink} strokeWidth="2.5" />
                    <text x="14" y="23" fontWeight="700">{current.date}</text>
                    <rect x="14" y="38" width="12" height="12" rx="3" fill={colors.covid} /><text x="34" y="47">{visible.covid ? `COVID-19 ${detail("covid")}` : "COVID-19: hidden"}</text>
                    <rect x="14" y="62" width="12" height="12" rx="3" fill={colors.flu} /><text x="34" y="71">{visible.flu ? `Influenza ${detail("flu")}` : "Influenza: hidden"}</text>
                </g>
            </svg></div>
            <div className="trend-scrubber">
                <div className="trend-selected" aria-live="polite"><strong>{current.date}</strong><div>{visible.covid && <span><i className="legend-line legend-line--covid" aria-hidden="true" />COVID-19 {detail("covid")}</span>}{visible.flu && <span><i className="legend-line legend-line--flu" aria-hidden="true" />Influenza {detail("flu")}</span>}</div></div>
                <input aria-label="Select a date for positivity rates" aria-valuetext={current.date} type="range" min="0" max={rows.length - 1} step="1" value={selectedIndex} disabled={rows.length === 1} onInput={selectFromSlider} onChange={selectFromSlider} />
                <p>Drag the slider or use arrow keys to select a date. Hover over the chart to view values.</p>
            </div>
            <p className="trend-footnote">Lines break when no tests are available. Influenza A/B rates use pooled positive and test counts, not an average of percentages. Staff filtering is unavailable because this demo dataset has no staff identifiers.</p>
        </section>
    </div>;
}
