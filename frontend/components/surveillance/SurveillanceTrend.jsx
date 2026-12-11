"use client";

import { useEffect, useRef, useState } from "react";
import { chartPath, chartValue, formatCount, metricAt } from "../../lib/surveillance.js";
import { SeriesSwatch } from "../KpiStrip.jsx";
import { useInteractionLive } from "./useInteractionLive.js";

export default function SurveillanceTrend({ title, id, points, series: allSeries, selectedSeries, onToggle, rolling, activeDate, onActiveDate, laboratory = false }) {
    const container = useRef(null);
    const [readoutLive, liveHandlers] = useInteractionLive();
    const [width, setWidth] = useState(900);
    useEffect(() => {
        const observer = new ResizeObserver(([entry]) => setWidth(Math.max(260, Math.min(900, entry.contentRect.width))));
        observer.observe(container.current);
        return () => observer.disconnect();
    }, []);
    const left = width < 500 ? 44 : 66;
    const right = width - 24;
    const series = allSeries.filter((item) => selectedSeries.includes(item.id));
    const selected = Math.max(0, points.findIndex((point) => point.date === activeDate));
    const current = points[selected];
    const x = (index) => points.length === 1 ? (left + right) / 2 : left + index / (points.length - 1) * (right - left);
    const values = points.flatMap((point) => series.map((item) => chartValue(point, item.id, rolling) ??
        (laboratory && !rolling ? metricAt(point, item.id)?.observed_count ?? 0 : 0)));
    const max = Math.max(4, Math.ceil(Math.max(0, ...values) / 4) * 4);
    const y = (value) => 250 - value / max * 205;
    const tickStep = Math.max(1, Math.ceil(points.length / (width < 500 ? 3 : 6)));
    const selectFromPointer = (event) => {
        const rect = event.currentTarget.getBoundingClientRect();
        const position = (event.clientX - rect.left) / rect.width * width;
        const index = Math.max(0, Math.min(points.length - 1, Math.round((position - left) / (right - left) * (points.length - 1))));
        onActiveDate(points[index].date);
    };
    return <section className="gl-panel" aria-labelledby={id} {...liveHandlers}>
        <div className="section-heading"><h2 id={id}>{title}</h2><span className="gl-tag">{rolling ? "Trailing 7-day average" : "Daily patients"}</span></div>
        <p className="sw-note">{laboratory ? "Specimen collection date · Latest result revision available at the requested snapshot." : "Visit date · Distinct patients per symptom, per day."}</p>
        <div className="sw-chart-legend">{allSeries.map((item) => <button type="button" key={item.id} aria-pressed={selectedSeries.includes(item.id)} onClick={() => onToggle(item.id)}><svg width="32" height="12" aria-hidden="true"><line x1="0" x2="32" y1="6" y2="6" stroke={item.color} strokeWidth="2" strokeDasharray={item.dash} /></svg>{item.label}</button>)}</div>
        {series.length === 0 && <p role="status">Select a series in the legend to show its trend.</p>}
        <div ref={container} className="sw-chart-scroll" role="region" tabIndex={0} aria-label={`${title}. Use the shared range navigator to explore dates.`}>
            <svg className="sw-trend-svg" viewBox={`0 0 ${width} 300`} role="img" aria-label={`${title}. Gaps mean unavailable complete counts. Use the shared date-range navigator or touch a point to read exact values.`}
                onPointerMove={selectFromPointer} onPointerDown={selectFromPointer}>
                {[0, 1, 2, 3, 4].map((index) => <g key={index} className="sw-axis"><line x1={left} x2={right} y1={y(index * max / 4)} y2={y(index * max / 4)} /><text x={left - 12} y={y(index * max / 4) + 5} textAnchor="end">{index * max / 4}</text></g>)}
                {points.map((point, index) => (index % tickStep === 0 || index === points.length - 1) && <text className="sw-axis-label" key={point.date} x={x(index)} y="280" textAnchor="middle">{point.date.slice(5).replace("-", "/")}</text>)}
                <line x1={x(selected)} x2={x(selected)} y1="35" y2="250" stroke="var(--color-ink-muted)" strokeWidth="1" strokeDasharray="4 4" />
                {series.map((item) => <g key={item.id}>
                    <path d={chartPath(points, item.id, rolling, x, y)} fill="none" stroke={item.color} strokeWidth="2" strokeDasharray={item.dash} strokeLinejoin="round" strokeLinecap="round" />
                    {points.map((point, index) => {
                        const value = chartValue(point, item.id, rolling);
                        const metric = metricAt(point, item.id);
                        const observedOnly = value === null && laboratory && !rolling && metric?.count === null && !["future", "outside_period"].includes(metric.coverage);
                        if (!observedOnly && (value === null || index !== selected)) return null;
                        const actual = observedOnly ? metric.observed_count : value;
                        return <circle key={point.date} cx={x(index)} cy={y(actual)} r={index === selected ? 5 : observedOnly ? 3.5 : 2.5}
                            fill={observedOnly ? "var(--color-surface)" : item.color} stroke={item.color} strokeWidth="2">
                            <title>{`${point.date}: ${item.label}, ${formatCount(actual)} ${observedOnly ? "observed patients only; complete count unavailable" : rolling ? "patients, 7-day average" : "patients"}`}</title>
                        </circle>;
                    })}
                </g>)}
            </svg>
        </div>
        <div className="sw-chart-tooltip sw-chart-tooltip--compact" aria-live={readoutLive} aria-atomic="true">
            <strong>{current.date}</strong>
            <div>{series.map((item) => {
                const metric = metricAt(current, item.id);
                return <span key={item.id}><SeriesSwatch color={item.color} dash={item.dash} width={28} />{item.label}: <strong>{formatCount(chartValue(current, item.id, rolling))}</strong>
                    {metric?.count === null && <small>{metric.coverage} coverage · {metric.observed_count} observed (raw evidence)</small>}</span>;
            })}</div>
        </div>
        <p className="sw-note">{laboratory ? "Positive specimens are not new infections. Hollow markers are observed evidence only, never complete daily totals; they are not connected. " : "A patient may appear in several symptom series. "}Lines stop at unavailable values. {rolling && "Averages require seven complete calendar days; observed-only values are not averaged."}</p>
        <details><summary>View {laboratory ? "laboratory" : "symptom"} trend data as a table</summary><div className="sw-table-scroll" role="region" tabIndex={0} aria-label={`${title} data table`}><table className="sw-table"><caption className="visually-hidden">{`${title}, data`}</caption>
            <thead><tr><th scope="col">Date</th>{series.map((item) => <th scope="col" key={item.id}>{item.label}</th>)}<th scope="col">Feed coverage</th></tr></thead>
            <tbody>{points.map((point) => <tr key={point.date}><th scope="row">{point.date}</th>{series.map((item) => {
                const metric = metricAt(point, item.id);
                return <td key={item.id}>{formatCount(chartValue(point, item.id, rolling))}{metric?.count === null && <small> · {metric.observed_count} observed raw</small>}</td>;
            })}<td>{(laboratory ? point.laboratory_feed : point.symptom_feed).status}</td></tr>)}</tbody>
        </table></div></details>
    </section>;
}
