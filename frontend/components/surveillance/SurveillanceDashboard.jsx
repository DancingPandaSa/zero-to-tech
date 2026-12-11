"use client";

import { useEffect, useState } from "react";
import DateRangeFilter from "../DateRangeFilter.jsx";
import StatePanel from "../StatePanel.jsx";
import SymptomSnapshot from "./SymptomSnapshot.jsx";
import SymptomDistribution from "./SymptomDistribution.jsx";
import SurveillanceTrend from "./SurveillanceTrend.jsx";
import CohortOutcomes from "./CohortOutcomes.jsx";
import { getSurveillanceDashboard } from "../../lib/api.js";
import { laboratorySeries, symptomSeries, latestWindow, clampWindow } from "../../lib/surveillance.js";
import "../../css/surveillance.css";

export default function SurveillanceDashboard() {
    const [parameters, setParameters] = useState({ rolling_window: 7 });
    const [draft, setDraft] = useState(null);
    const [bounds, setBounds] = useState(null);
    const [state, setState] = useState({ status: "loading", bundle: null, error: null });
    const [retry, setRetry] = useState(0);
    const [selectedSymptoms, setSelectedSymptoms] = useState(["fever", "cough"]);
    const [activeDate, setActiveDate] = useState("");
    const [window, setWindow] = useState({ start: 0, end: 0 });
    const [rolling, setRolling] = useState(true);
    const [selectedLabs, setSelectedLabs] = useState(laboratorySeries.map((series) => series.id));

    useEffect(() => {
        let active = true;
        setState({ status: "loading", bundle: null, error: null });
        getSurveillanceDashboard(parameters).then((bundle) => {
            if (!active) return;
            const resolved = bundle.summary.meta.filters;
            setBounds((previous) => previous ?? { minDate: resolved.start_date, maxDate: resolved.end_date });
            setDraft({ start_date: resolved.start_date, end_date: resolved.end_date, selected_date: resolved.selected_date,
                visit_type: resolved.visit_type ?? "", rolling_window: resolved.rolling_window });
            setActiveDate(resolved.end_date);
            setWindow(latestWindow(bundle.trends.data.points));
            setState({ status: "ready", bundle, error: null });
        }).catch((error) => {
            if (active) setState({ status: "error", bundle: null, error });
        });
        return () => { active = false; };
    }, [parameters, retry]);

    const invalid = draft && (!draft.start_date || !draft.end_date || !draft.selected_date ||
        draft.start_date > draft.end_date || draft.selected_date < draft.start_date || draft.selected_date > draft.end_date);
    const apply = (event) => {
        event.preventDefault();
        if (!invalid) setParameters({ ...draft, rolling_window: 7 });
    };
    const bundle = state.bundle;
    const points = bundle?.trends.data.points ?? [];
    const visibleWindow = clampWindow(window, points.length);
    const visiblePoints = points.slice(visibleWindow.start, visibleWindow.end + 1);
    const chartDate = visiblePoints.some((point) => point.date === activeDate) ? activeDate : visiblePoints.at(-1)?.date;
    const changeWindow = (next) => setWindow(clampWindow(next, points.length));
    const toggle = (setter, id) => setter((previous) => previous.includes(id) ? previous.filter((value) => value !== id) : [...previous, id]);

    return <div className="sw-dashboard">
        <section className="gl-panel sw-filter-panel" aria-labelledby="surveillance-filters">
            <div className="section-heading"><h2 id="surveillance-filters">Page filters</h2><span className="gl-tag">Changes every count</span></div>
            <p>Follow documented symptoms and laboratory-positive patients. Counts are not diagnoses or forecasts.</p>
            {draft && bounds && <form onSubmit={apply}>
                <DateRangeFilter startDate={draft.start_date} endDate={draft.end_date} {...bounds}
                    onChange={({ startDate, endDate }) => setDraft((previous) => ({ ...previous, start_date: startDate, end_date: endDate,
                        selected_date: startDate && endDate && startDate <= endDate ? previous.selected_date < startDate ? startDate : previous.selected_date > endDate ? endDate : previous.selected_date : previous.selected_date }))} />
                <div className="sw-filter-grid">
                    <label className="cartoon-field">Selected day<input className="cartoon-input" type="date" value={draft.selected_date} min={draft.start_date} max={draft.end_date} required onChange={(event) => setDraft({ ...draft, selected_date: event.target.value })} /></label>
                    <label className="cartoon-field">Visit type<select className="cartoon-input" value={draft.visit_type} onChange={(event) => setDraft({ ...draft, visit_type: event.target.value })}><option value="">All visits</option><option value="outpatient">Outpatient</option><option value="emergency">Emergency</option><option value="inpatient">Inpatient</option></select></label>

                    <button className="cartoon-button cartoon-button--primary" type="submit" disabled={Boolean(invalid) || state.status === "loading"}>Apply filters</button>
                </div>
                {invalid && <p role="alert" className="sw-alert">Choose an ordered date range and a selected day inside it.</p>}
            </form>}
        </section>
        {state.status === "loading" && <StatePanel appearance="scientific" kind="loading" title="Loading Symptom Watch data…"><p>Loading patient counts and independent feed coverage.</p></StatePanel>}
        {state.status === "error" && <StatePanel appearance="scientific" kind="error" title="Symptom Watch data could not be loaded"><p>{state.error.message}</p>{state.error.requestId && <p>Request ID: {state.error.requestId}</p>}<button className="cartoon-button" onClick={() => setRetry((value) => value + 1)}>Try again</button></StatePanel>}
        {bundle && <>
            <section className="sw-coverage gl-panel" aria-label="Data coverage information">
                <div><strong>Symptom feed</strong><span className="gl-tag">{bundle.summary.data.snapshot.quality.symptom_feed.status}</span><p>{bundle.summary.data.snapshot.quality.symptom_feed.reason}</p></div>
                <div><strong>Laboratory feed</strong><span className="gl-tag">{bundle.summary.data.snapshot.quality.laboratory_feed.status}</span><p>{bundle.summary.data.snapshot.quality.laboratory_feed.reason}</p></div>
                <p className="sw-note">{bundle.summary.meta.reporting_timezone} · Snapshot {bundle.summary.meta.filters.as_of} · {bundle.summary.meta.laboratory_coverage_version ?? "No lab coverage supplement"}</p>
            </section>
            {bundle.summary.data.snapshot.quality.observed_encounters === 0 && <StatePanel appearance="scientific" kind="empty" title={bundle.summary.data.snapshot.quality.symptom_feed.status === "complete" ? "No visits on this day" : "No complete visit count available"}><p>{bundle.summary.data.snapshot.quality.symptom_feed.status === "complete" ? "This is a genuine zero in the synthetic feed. Other dates remain available below." : "No observed visits does not establish zero patients when feed coverage is incomplete."}</p></StatePanel>}
            <SymptomSnapshot snapshot={bundle.summary.data.snapshot} definitions={bundle.summary.meta.definitions} />
            <SymptomDistribution data={bundle.symptoms.data} />
            <section className="gl-panel sw-navigator" aria-labelledby="sw-navigator-title">
                <div className="section-heading"><h2 id="sw-navigator-title">Chart display window</h2><span className="gl-tag">Charts only</span></div>
                <div className="sw-presets" role="group" aria-label="Date range presets">{[7, 14, 30, 90, null].map((days) => {
                    const preset = latestWindow(points, days);
                    return <button className="cartoon-button" key={days ?? "all"} aria-pressed={window.start === preset.start && window.end === preset.end} onClick={() => changeWindow(preset)}>{days ? `${days}D` : "All"}</button>;
                })}</div>
                <div className="sw-window-controls">
                    <label className="cartoon-field" htmlFor="sw-window-start">Chart start: {visiblePoints[0]?.date}<input id="sw-window-start" type="range" min="0" max={Math.max(0, points.length - 1)} value={visibleWindow.start} aria-valuetext={visiblePoints[0]?.date} onChange={(event) => changeWindow({ start: Number(event.target.value), end: visibleWindow.end })} /></label>
                    <label className="cartoon-field" htmlFor="sw-window-end">Chart end: {visiblePoints.at(-1)?.date}<input id="sw-window-end" type="range" min={visibleWindow.start} max={Math.max(0, points.length - 1)} value={visibleWindow.end} aria-valuetext={visiblePoints.at(-1)?.date} onChange={(event) => changeWindow({ start: visibleWindow.start, end: Number(event.target.value) })} /></label>
                </div>
                <div className="sw-presets" role="group" aria-label="Trend display"><button className="cartoon-button" aria-pressed={!rolling} onClick={() => setRolling(false)}>Daily counts</button><button className="cartoon-button" aria-pressed={rolling} onClick={() => setRolling(true)}>7-day average</button></div>
                <p className="sw-note">Drag either range handle or use arrow keys. Both charts share these dates and the hover cursor. Snapshot cards use the selected day above.</p>
            </section>
            <SurveillanceTrend id="symptom-trend-title" title="Symptom trends" points={visiblePoints} series={symptomSeries} selectedSeries={selectedSymptoms} onToggle={(id) => toggle(setSelectedSymptoms, id)} rolling={rolling} activeDate={chartDate} onActiveDate={setActiveDate} />
            <SurveillanceTrend id="laboratory-trend-title" title="Laboratory-positive patient trends" points={visiblePoints} series={laboratorySeries} selectedSeries={selectedLabs} onToggle={(id) => toggle(setSelectedLabs, id)} rolling={rolling} activeDate={chartDate} onActiveDate={setActiveDate} laboratory />
        </>}
        <CohortOutcomes scope={bundle?.summary.meta.filters ?? null} />
        {bundle && <>
            <details className="gl-panel sw-definitions"><summary>Data quality and definitions</summary>
                <ul><li><strong>Distinct patients:</strong> repeated encounters count once per patient, metric and day. Period uniques are calculated separately.</li><li><strong>Overlapping symptoms:</strong> one patient can appear in several series. Total symptomatic patients is their union.</li><li><strong>Date basis:</strong> symptoms use visit dates; positive specimens use collection dates. Onset, result and availability times remain separate.</li><li><strong>Revisions:</strong> only the latest laboratory revision available at the snapshot is counted. Pending, cancelled, indeterminate and untested records are not negatives.</li><li><strong>Coverage:</strong> independent feeds may be complete, partial, missing or unknown. A dash means unavailable, not zero. Observed evidence is labelled separately.</li><li><strong>ILI:</strong> acute respiratory illness, measured fever at least 38°C, current self cough, and onset 0–10 calendar days before the same encounter. Missing eligibility information stays insufficient; ILI is not confirmed influenza.</li><li><strong>Synthetic limits:</strong> these are fictional patients, unrelated to Virus Tracker or Germ Detective requests. No individual risk, outcome conversion or prediction is calculated.</li></ul>
                <details><summary>View API definitions and limitations</summary>{bundle.summary.meta.definitions.map((definition) => <p key={definition.metric_id}><strong>{definition.label}:</strong> {definition.counting_rule}</p>)}{bundle.summary.meta.warnings.map((warning) => <p key={warning}>{warning}</p>)}</details>
            </details>
        </>}
    </div>;
}
