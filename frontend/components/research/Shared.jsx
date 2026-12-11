"use client";
import { useEffect, useId, useRef, useState } from "react";
import StatePanel from "../StatePanel.jsx";
import { researchNumber as number, researchFraction, researchPath } from "../../lib/research-lab.js";

export function ResearchState({ state, children }) {
    if (state.loading) return <StatePanel kind="loading" title="Opening the research notebook…" />;
    if (state.error) return <StatePanel kind="error" title="Research could not be loaded"><p>{state.error.message}</p><small>Request ID: {state.error.requestId ?? "Unavailable"}</small></StatePanel>;
    if (!state.result?.data || Object.keys(state.result.data).length === 0) return <StatePanel kind="empty" title="No research results are available." />;
    return children(state.result.data, state.result.metadata);
}
export function Select({ label, value, onChange, options }) {
    return <label className="rl-select">{label}<select value={value} onChange={event => onChange(event.target.value)}>{options.map(option => {
        const item = typeof option === "object" ? option : { id: String(option), label: String(option) };
        return <option key={item.id} value={item.id}>{item.label ?? item.id}</option>;
    })}</select></label>;
}
export function Cards({ items }) {
    return <div className="rl-cards">{items.map(([label, value]) => <div key={label}><span>{label}</span><strong>{value}</strong></div>)}</div>;
}
export function Table({ title, columns, rows }) {
    return <details className="rl-table"><summary>{title}</summary><div tabIndex={0} role="region" aria-label={title}><table><thead><tr>{columns.map(c => <th key={c} scope="col">{c}</th>)}</tr></thead><tbody>{rows.map((row,i) => <tr key={i}>{row.map((cell,j) => <td key={j}>{number(cell)}</td>)}</tr>)}</tbody></table>{rows.length === 0 && <p>No rows are available for this selection.</p>}</div></details>;
}
export function Provenance({ metadata }) {
    return <details className="rl-definitions"><summary>Definitions, limitations & provenance</summary>{metadata.definitions.map(text => <p key={text}>{text}</p>)}{metadata.limitations.map(text => <p key={text}>{text}</p>)}<p>Phase {metadata.phase} · {metadata.version} · {metadata.availability}</p>{metadata.provenance.map(p => <p key={p.artifact}><strong>{p.artifact}</strong><br /><code>{p.sha256}</code></p>)}</details>;
}
export function MetricFractions({ evaluation }) {
    return <Cards items={[["Precision: TP / (TP + FP)", researchFraction(evaluation.precision)], ["Recall: TP / (TP + FN)", researchFraction(evaluation.recall)], ["False-positive rate: FP / (FP + TN)", researchFraction(evaluation.false_positive_rate)], ["Event detection: detected / evaluable", researchFraction(evaluation.event_detection_rate)]]} />;
}

export function ResearchChart({ title, unit, points, series, bands = [], markers = [] }) {
    const host = useRef(null);
    const clipId = useId();
    const [width, setWidth] = useState(850);
    const [active, setActive] = useState(0);
    const [hidden, setHidden] = useState([]);
    useEffect(() => { const observer = new ResizeObserver(([e]) => setWidth(Math.max(235, Math.min(1100, e.contentRect.width)))); if (host.current) observer.observe(host.current); return () => observer.disconnect(); }, []);
    useEffect(() => { setActive(0); setHidden([]); }, [title]);
    const visible = series.filter(s => !hidden.includes(s.key));
    const values = points.flatMap(p => visible.map(s => p[s.key]).filter(v => v !== null && v !== undefined));
    const min = Math.min(0, ...values), max = Math.max(1, ...values), span = max - min;
    const left = width < 400 ? 44 : 64, right = width - 20;
    const x = i => left + i / Math.max(1, points.length - 1) * (right - left);
    const y = value => 224 - (value - min) / span * 190;
    const index = Math.min(active, Math.max(0, points.length - 1)), current = points[index];
    const selectPointer = event => { const box = event.currentTarget.getBoundingClientRect(); const pos = (event.clientX - box.left) / box.width * width; setActive(Math.max(0, Math.min(points.length - 1, Math.round((pos - left) / (right - left) * (points.length - 1))))); };
    if (!points.length) return <section className="rl-chart" ref={host}><h3>{title}</h3><StatePanel kind="empty" title="No chart observations for this selection." /></section>;
    return <section className="rl-chart" ref={host}>
        <h3>{title}</h3><p className="rl-note">{unit} · Gaps mean unavailable values. Touch or use the point slider to inspect.</p>
        <div className="rl-legend">{series.map((s,i) => <button type="button" key={s.key} aria-pressed={!hidden.includes(s.key)} onClick={() => setHidden(hidden.includes(s.key) ? hidden.filter(k => k !== s.key) : [...hidden, s.key])}><i style={{ background: s.color }} />{s.label}{i ? " (dashed)" : ""}</button>)}</div>
        {!visible.length ? <p role="status">All series are hidden. Select a legend button to restore them.</p> : !values.length && <p role="status">No supported values are available for the visible series. N/A is unavailable, never zero.</p>}
        <svg viewBox={`0 0 ${width} 265`} role="img" aria-label={`${title}, ${unit}. Exact values follow in a table.`} onPointerDown={selectPointer} onPointerMove={selectPointer}>
            <defs><clipPath id={clipId}><rect x={left-4} y="30" width={right-left+8} height="198" /></clipPath></defs>
            <g clipPath={`url(#${clipId})`}>
            {bands.map((band,i) => { const ids = points.map((p,j) => p.date >= band.start_date && p.date <= band.end_date ? j : -1).filter(j => j >= 0); return ids.length ? <rect key={i} x={Math.max(left,x(ids[0])-2)} y="30" width={Math.max(4,x(ids.at(-1))-x(ids[0])+4)} height="194" fill="var(--color-butter)" opacity=".55"><title>Ground truth: {band.start_date} to {band.end_date}</title></rect> : null; })}
            </g>
            {[0,1,2,3,4].map(i => { const v = min + span * i / 4; return <g key={i}><line x1={left} x2={right} y1={y(v)} y2={y(v)} stroke="var(--color-grid)" /><text x={left-6} y={y(v)+4} textAnchor="end" fontSize="11">{number(v)}</text></g>; })}
            <g clipPath={`url(#${clipId})`}>
            {visible.map((s,i) => <path key={s.key} d={researchPath(points.map(p => p[s.key]),x,y)} fill="none" stroke={s.color} strokeWidth="2.5" strokeDasharray={series.findIndex(item => item.key === s.key) > 0 ? "5 4" : undefined} />)}
            {points.map((p,i) => visible.includes(series[0]) && markers[i] && p[series[0].key] != null ? <circle key={i} cx={x(i)} cy={y(p[series[0].key])} r="4" fill="var(--color-alert)"><title>{p.date}: statistical detection</title></circle> : null)}
            </g>
            <line x1={x(index)} x2={x(index)} y1="30" y2="224" stroke="var(--color-ink-muted)" strokeDasharray="3 4" />
            {(width < 400 ? [0, points.length-1] : [0, Math.floor((points.length-1)/2), points.length-1]).map((i,j,array) => <text key={j} x={x(i)} y="250" fontSize="11" textAnchor={j === 0 ? "start" : j === array.length-1 ? "end" : "middle"}>{width < 400 && /^\d{4}-\d{2}-\d{2}$/.test(points[i].date) ? points[i].date.slice(5) : points[i].date}</text>)}
        </svg>
        <label className="rl-slider">Selected observation · {title} <input type="range" min="0" max={points.length-1} value={index} onChange={e => setActive(Number(e.target.value))} /></label>
        <div className="rl-tooltip" aria-live="polite"><strong>{current?.date}</strong>{current?.laboratory_date && <span>Laboratory date: {current.laboratory_date}</span>}{series.map(s => <span key={s.key}>{s.label}: {number(current?.[s.key])}</span>)}</div>
        <Table title={`${title}: exact data table`} columns={["Date", ...series.map(s => s.label)]} rows={points.map(p => [p.date, ...series.map(s => p[s.key])])} />
    </section>;
}

export function ResearchSection({ available, children }) {
    return available?.status === "unavailable"
        ? <StatePanel kind="error" title="This research section is unavailable"><p>{available.message} Other research sections remain accessible.</p></StatePanel>
        : children;
}
