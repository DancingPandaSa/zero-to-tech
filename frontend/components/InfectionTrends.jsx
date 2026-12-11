"use client";

import { useState } from "react";
import { SeriesSwatch } from "./KpiStrip.jsx";
import { virusTrackerChart as colors, virusTrackerDashes as dashes } from "../lib/chartTheme.js";

// Colours come from lib/chartTheme.js (copies of the --gl-* tokens, checked by a test). SVG
// presentation attributes are literal so the chart also renders without the stylesheet.
// Influenza is dashed so the two series differ by more than hue.
const VIEW_WIDTH = 1160;   // plot area ends at x = 1032; the rest holds the direct end labels
const shortDate = (date) => date.slice(5).replace("-", "/");
const rate = (positive, tests) => tests ? positive / tests * 100 : null;
const formatRate = (value) => value === null ? "— (no tests)" : `${value.toFixed(2)}%`;
const xAt = (i, length) => 72 + (i + 0.5) * 960 / length;
const yAt = (value, max) => 300 - value / max * 240;
const SERIES_LABEL = { covid: "COVID-19", flu: "Influenza A+B" };
const LABEL_GAP = 18;   // minimum vertical distance between the two end labels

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

// Direct labels at the right edge, level with each visible series' last value with data.
// Labels that would overlap are pushed apart; a series with no data at all gets no label.
function endLabels(rows, keys, max) {
    const labels = keys.map((key) => {
        const last = rows.findLastIndex((day) => day[key] !== null);
        return last < 0 ? null : { key, y: yAt(rows[last][key], max) };
    }).filter(Boolean).sort((a, b) => a.y - b.y);
    if (labels.length === 2 && labels[1].y - labels[0].y < LABEL_GAP) labels[1].y = labels[0].y + LABEL_GAP;
    return labels;
}

function Axes({ daily, max, percent = false }) {
    const step = Math.max(1, Math.ceil(daily.length / 7));
    return <g className="trend-axes">
        {[0, 1, 2, 3, 4].map((n) => <g key={n}>
            <line className={n === 0 ? "trend-axes__zero" : undefined} x1="72" x2="1032" y1={yAt(n * max / 4, max)} y2={yAt(n * max / 4, max)} />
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
        const x = (event.clientX - rect.left) / rect.width * VIEW_WIDTH;
        setSelected(Math.max(0, Math.min(rows.length - 1, Math.floor((x - 72) / 960 * rows.length))));
    };
    const visibleKeys = ["covid", "flu"].filter((key) => visible[key]);

    return <div className="infection-trends">
        <section className="gl-panel trend-panel" aria-labelledby="positivity-heading">
            <div className="trend-heading">
                <div><h2 id="positivity-heading">Positivity rate, daily</h2>
                    <p className="trend-formula">Positive results / test result items, for each pathogen group</p></div>
                <span className="gl-tag">Daily</span>
            </div>
            <fieldset className="trend-toggles"><legend className="visually-hidden">Series shown</legend>
                {["covid", "flu"].map((key) => <label key={key} className="trend-toggle"><input type="checkbox" checked={visible[key]} onChange={() => setVisible((previous) => ({ ...previous, [key]: !previous[key] }))} /><SeriesSwatch color={colors[key]} dash={dashes[key]} />{SERIES_LABEL[key]}</label>)}
            </fieldset>
            {!visible.covid && !visible.flu && <p role="status" className="gl-note">Select at least one pathogen to display its trend.</p>}
            <div className="trend-chart-scroll" role="region" tabIndex={0} aria-label="Positivity rate chart (scrolls sideways on small screens)"><svg className="trend-chart" viewBox={`0 0 ${VIEW_WIDTH} 350`} role="img" aria-label="Daily positivity rate chart. Use the date slider below to view exact values." onPointerMove={pickDate}>
                <Axes daily={rows} max={maxRate} percent />
                <line x1={selectedX} x2={selectedX} y1="60" y2="300" stroke={colors.guide} strokeWidth="1" strokeDasharray="4 4" />
                {visibleKeys.map((key) => <g key={key}>
                    <path d={linePath(rows.map((day) => day[key]), maxRate)} fill="none" stroke={colors[key]} strokeWidth="2" strokeDasharray={dashes[key]} strokeLinejoin="round" strokeLinecap="round" />
                    {rows.map((day, i) => day[key] !== null && <circle key={day.date} cx={xAt(i, rows.length)} cy={yAt(day[key], maxRate)} r={i === selectedIndex ? 5.5 : 3} fill={colors.surface} stroke={colors[key]} strokeWidth="2"><title>{`${day.date} ${SERIES_LABEL[key]}: ${formatRate(day[key])}`}</title></circle>)}
                </g>)}
                <g className="trend-end-labels" aria-hidden="true">
                    {endLabels(rows, visibleKeys, maxRate).map((label) => <text key={label.key} x="1044" y={label.y + 5}>{SERIES_LABEL[label.key]}</text>)}
                </g>
                <g className="trend-tooltip" transform={`translate(${tooltipX}, 4)`} pointerEvents="none">
                    <rect width="316" height="88" rx="4" fill={colors.surface} stroke={colors.border} strokeWidth="1" />
                    <text x="14" y="23" fontWeight="600">{current.date}</text>
                    <line x1="14" x2="30" y1="44" y2="44" stroke={colors.covid} strokeWidth="2" /><text x="38" y="48">{visible.covid ? `COVID-19 ${detail("covid")}` : "COVID-19: hidden"}</text>
                    <line x1="14" x2="30" y1="68" y2="68" stroke={colors.flu} strokeWidth="2" strokeDasharray={dashes.flu} /><text x="38" y="72">{visible.flu ? `Influenza ${detail("flu")}` : "Influenza: hidden"}</text>
                </g>
            </svg></div>
            <div className="trend-scrubber">
                <div className="trend-selected" aria-live="polite"><strong>{current.date}</strong><div>{visible.covid && <span><SeriesSwatch color={colors.covid} dash={dashes.covid} />COVID-19 {detail("covid")}</span>}{visible.flu && <span><SeriesSwatch color={colors.flu} dash={dashes.flu} />Influenza {detail("flu")}</span>}</div></div>
                <input aria-label="Select a date for positivity rates" aria-valuetext={current.date} type="range" min="0" max={rows.length - 1} step="1" value={selectedIndex} disabled={rows.length === 1} onInput={selectFromSlider} onChange={selectFromSlider} />
                <p>Drag the slider or use the arrow keys to select a date. Hover over the chart to view values.</p>
            </div>
            <p className="gl-note trend-footnote">Lines break when no tests are available. Influenza A/B rates use pooled positive and test counts, not an average of percentages. Staff filtering is unavailable because this demo dataset has no staff identifiers.</p>
        </section>

        <section className="gl-panel trend-panel" aria-labelledby="testing-heading">
            <div className="trend-heading">
                <div><h2 id="testing-heading">Test result items, daily</h2>
                    <p className="gl-meta">Test result items, not unique patients. COVID-19 and influenza A/B are counted separately.</p></div>
                <div className="trend-legend"><span><i className="legend-bar" aria-hidden="true" />Tests</span><span><SeriesSwatch color={colors.positive} />Positive results</span></div>
            </div>
            <div className="trend-chart-scroll" role="region" tabIndex={0} aria-label="Daily testing chart (scrolls sideways on small screens)"><svg className="trend-chart" viewBox={`0 0 ${VIEW_WIDTH} 350`} role="img" aria-label="Daily test counts as bars and positive results as a line. Expand the table below for exact values.">
                <Axes daily={rows} max={maxTests} />
                <line x1={selectedX} x2={selectedX} y1="60" y2="300" stroke={colors.guide} strokeWidth="1" strokeDasharray="4 4" />
                {rows.map((day, i) => <g key={day.date}><title>{`${day.date}: ${day.tests} tests, ${day.positives} positive`}</title>
                    <rect x={xAt(i, rows.length) - barWidth / 2} y={yAt(day.tests, maxTests)} width={barWidth} height={300 - yAt(day.tests, maxTests)} fill={colors.tests} />
                    {/* The light fill is below 3:1 on white, so a top edge in the boundary grey (3.25:1) carries the bar height (WCAG 1.4.11). */}
                    {day.tests > 0 && <line x1={xAt(i, rows.length) - barWidth / 2} x2={xAt(i, rows.length) + barWidth / 2} y1={yAt(day.tests, maxTests)} y2={yAt(day.tests, maxTests)} stroke={colors.border} strokeWidth="2" />}
                </g>)}
                <path d={linePath(rows.map((day) => day.positives), maxTests)} fill="none" stroke={colors.positive} strokeWidth="2" strokeLinejoin="round" />
                {rows.map((day, i) => <circle key={day.date} cx={xAt(i, rows.length)} cy={yAt(day.positives, maxTests)} r="4" fill={colors.surface} stroke={colors.positive} strokeWidth="2" />)}
            </svg></div>
            <p className="trend-test-selection">{current.date}: {current.tests} tests, {current.positives} positive</p>
            <details><summary>Daily testing data (table)</summary><div className="daily-table-container" role="region" tabIndex={0} aria-label="Daily testing data"><table className="daily-table"><caption className="visually-hidden">Daily testing data</caption><thead><tr><th scope="col">Date</th><th scope="col">Tests</th><th scope="col">Positive results</th></tr></thead><tbody>{rows.map((day) => <tr key={day.date}><th scope="row">{day.date}</th><td>{day.tests}</td><td>{day.positives}</td></tr>)}</tbody></table></div></details>
        </section>
    </div>;
}
