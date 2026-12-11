"use client";
import { useEffect, useState } from "react";
import StatePanel from "../StatePanel.jsx";
import CohortSummary from "./CohortSummary.jsx";
import CohortVisualization from "./CohortVisualization.jsx";
import { ApiError, getSurveillanceOutcomes, surveillanceQuery } from "../../lib/api.js";
import { symptomSeries } from "../../lib/surveillance.js";
import { cohortQuery, validateCohortFlows } from "../../lib/cohort-outcomes.js";
import "../../css/cohort-outcomes.css";

const SELECTIONS = [{ id: "total_symptomatic", label: "Any tracked symptom" }, ...symptomSeries, { id: "ili", label: "Influenza-like illness (ILI)" }];
const DEFAULT_FILTERS = { selection: "total_symptomatic", as_of: "" };
export default function CohortOutcomes({ scope }) {
    const [filters, setFilters] = useState(DEFAULT_FILTERS);
    const [draft, setDraft] = useState(DEFAULT_FILTERS);
    const [state, setState] = useState({ status: "loading", response: null, error: null, key: "" });
    const [retry, setRetry] = useState(0);
    const query = scope ? cohortQuery(scope, filters) : null;
    const key = query ? surveillanceQuery(query) : state.key;
    useEffect(() => {
        if (!key) return;
        let active = true;
        setState({ status: "loading", response: null, error: null, key });
        getSurveillanceOutcomes(Object.fromEntries(new URLSearchParams(key))).then((response) => {
            try { validateCohortFlows(response.data); }
            catch (error) { throw new ApiError(error.message, { code: "INCONSISTENT_COHORT_RESPONSE", requestId: response.meta.request_id }); }
            if (active) setState({ status: "ready", response, error: null, key });
        }).catch((error) => {
            if (active) setState({ status: "error", response: null, error, key });
        });
        return () => { active = false; };
    }, [key, retry]);
    if (!scope) return null;
    const cutoff = draft.as_of || scope.as_of;
    const invalid = !/(Z|[+-]\d{2}:\d{2})$/.test(cutoff) || !Number.isFinite(Date.parse(cutoff));
    const response = state.key === key ? state.response : null;
    const loading = state.key !== key || state.status === "loading";
    return <section className="gl-panel co-section" aria-labelledby="cohort-outcomes-title">
        <div className="section-heading"><h2 id="cohort-outcomes-title">Symptom-to-laboratory outcomes</h2><span className="co-tags"><span className="gl-tag">This section only</span><span className="gl-tag">Linked synthetic cohort</span></span></div>
        <p>Follow one explicitly linked index encounter per patient using synthetic symptom and laboratory records.</p>
        <div className="co-scope"><strong>Cohort selection: {scope.start_date} to {scope.end_date}</strong><span>{scope.visit_type ?? "All visit types"} · {scope.as_of ? "Asia/Taipei visit dates" : ""}</span><p className="sw-note">Uses applied page dates and visit type. Snapshot day and trend navigator are independent.</p></div>
        <form className="co-filter-grid" onSubmit={(event) => { event.preventDefault(); if (!invalid) setFilters({ ...draft }); }}>
            <label className="cartoon-field">Index symptom or syndrome<select className="cartoon-input" value={draft.selection} onChange={(event) => setDraft({ ...draft, selection: event.target.value })}>
                {SELECTIONS.map((row) => <option key={row.id} value={row.id}>{row.label}</option>)}
            </select></label>
            <label className="cartoon-field">Historical as_of (timezone required)<input className="cartoon-input" type="text" value={cutoff} onChange={(event) => setDraft({ ...draft, as_of: event.target.value })} aria-describedby="co-cutoff-help" /></label>
            <div className="cartoon-field"><span>Specimen follow-up</span><strong className="co-window">{response?.meta.filters.follow_up_days ?? 7} days · Experimental</strong></div>
            <button className="cartoon-button cartoon-button--primary" type="submit" disabled={invalid || loading}>Apply cohort filters</button>
        </form>
        <p id="co-cutoff-help" className="sw-note">The cutoff includes evidence available by that instant; include its timezone. Clear to use the page snapshot. Specimens: [index visit, +168 hours), even beyond the selection end. Experimental, not a clinical standard.</p>
        {invalid && <p role="alert" className="sw-alert">Enter a valid timestamp with Z or an explicit timezone offset.</p>}
        {loading && <StatePanel appearance="scientific" kind="loading" title="Loading cohort outcomes…"><p>Loading cohort membership, outcome counts and conserved flows.</p></StatePanel>}
        {state.key === key && state.status === "error" && <StatePanel appearance="scientific" kind="error" title="Cohort outcomes could not be loaded"><p>{state.error.message}</p>{state.error.requestId && <p>Request ID: {state.error.requestId}</p>}<button className="cartoon-button" onClick={() => setRetry((value) => value + 1)}>Try cohort again</button></StatePanel>}
        {response && <>
            <p className="co-response-scope">Showing {SELECTIONS.find((row) => row.id === response.meta.filters.selection)?.label ?? response.meta.filters.selection} · Evidence available as of <strong>{response.meta.filters.as_of}</strong></p>
            <div className="co-notices"><span className="gl-tag">Index feed: {response.data.quality.index_feed_complete ? "complete" : "incomplete"}</span><span className="gl-tag">Untested: Not established</span><p className="sw-note">No visible laboratory record does not prove that testing did not occur. Untested ascertainment remains unavailable.</p></div>
            <CohortSummary data={response.data} />
            <CohortVisualization key={key} data={response.data} requestId={response.meta.request_id} />
            <details className="co-details"><summary>Coverage, cohort definitions and limitations</summary><p>Linkage-excluded patients: {response.data.linkage_excluded_patients.observed_count} observed. They remain in the cohort denominator. No individual infection probability or causal symptom-to-diagnosis claim is calculated.</p>
                {response.meta.warnings.map((warning) => <p key={warning}>{warning}</p>)}
                <details><summary>Read the API counting definitions</summary>{Object.entries(response.meta.definitions).map(([id, text]) => <p key={id}><strong>{id.replaceAll("_", " ")}:</strong> {text}</p>)}</details>
                <p className="sw-note">{response.meta.dataset_id} · {response.meta.definition_version} · Request ID: {response.meta.request_id}</p>
            </details>
        </>}
    </section>;
}
