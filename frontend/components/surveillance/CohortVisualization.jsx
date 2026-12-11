"use client";
import { useEffect, useMemo, useState } from "react";
import StatePanel from "../StatePanel.jsx";
import CohortSankey from "./CohortSankey.jsx";
import CohortOutcomeTable from "./CohortOutcomeTable.jsx";
import { useInteractionLive } from "./useInteractionLive.js";
import { countText, fractionText, layoutCohortSankey, outcomeColor, outcomeCountText } from "../../lib/cohort-outcomes.js";

export default function CohortVisualization({ data, requestId }) {
    const [mode, setMode] = useState("sankey");
    const [detail, setDetail] = useState(null);
    const [readoutLive, liveHandlers] = useInteractionLive();
    useEffect(() => { if (window.matchMedia("(max-width: 600px)").matches) setMode("bars"); }, []);
    const geometry = useMemo(() => {
        try { return { layout: layoutCohortSankey(data) }; }
        catch (error) { return { error }; }
    }, [data]);
    const selected = detail ?? { label: "Observed index cohort", count: data.total_cohort_patients.observed_count };
    const selectedOutcome = data.outcomes.find((row) => row.outcome_id === selected.outcomeId);
    const inspectOutcome = (row) => setDetail({ label: row.label, count: row.observed_count, outcomeId: row.outcome_id });
    if (geometry.error) return <StatePanel appearance="scientific" kind="error" title="Outcome flows could not be verified"><p>{geometry.error.message}</p><p>Request ID: {requestId}</p></StatePanel>;
    return <div className="co-visualization" {...liveHandlers}>
        <div className="co-modes" role="group" aria-label="Outcome visualization mode"><button className="cartoon-button" aria-pressed={mode === "sankey"} onClick={() => setMode("sankey")}>Sankey diagram</button><button className="cartoon-button" aria-pressed={mode === "bars"} onClick={() => setMode("bars")}>Horizontal bar chart</button></div>
        <p className="sw-note">Observed cohort classifications · All categories come from the API. Unknown and excluded patients remain accounted for. No categories are merged.</p>
        {data.total_cohort_patients.observed_count === 0 ? <StatePanel appearance="scientific" kind="empty" title={data.total_cohort_patients.count === 0 ? "No qualifying cohort patients" : "No observed cohort patients"}><p>{data.total_cohort_patients.count === 0 ? "No patients meet these documented selection rules." : "The index feed is incomplete; no observed patients does not establish an empty population."}</p></StatePanel>
            : mode === "sankey" ? <CohortSankey layout={geometry.layout} onInspect={setDetail} />
                : <div className="co-bars" role="group" aria-label="Whole observed cohort outcome distribution">{data.outcomes.map((row) => <button type="button" className="co-bar-row" data-outcome={row.outcome_id} data-observed-count={row.ascertainment === "unavailable" ? "" : row.observed_count} key={row.outcome_id} onFocus={() => inspectOutcome(row)} onClick={() => inspectOutcome(row)}
                    aria-label={`${row.label}: ${outcomeCountText(row)}${row.ascertainment === "unavailable" ? "" : " observed patients"}. Whole observed cohort: ${fractionText(row.whole_cohort_proportion)}`}>
                    <span className="co-bar-label">{row.label}</span><strong>{outcomeCountText(row)}</strong>
                    <span className={`co-bar-track ${row.ascertainment === "unavailable" ? "co-bar-track--unavailable" : ""}`} aria-hidden="true">{row.ascertainment !== "unavailable" && row.whole_cohort_proportion.value !== null && <span style={{ width: `${row.whole_cohort_proportion.value * 100}%`, background: outcomeColor(row.outcome_id) }} />}</span>
                    <small>{fractionText(row.whole_cohort_proportion)} · classified patients / all observed index patients</small>
                </button>)}</div>}
        <div className="co-tooltip" aria-live={readoutLive} aria-atomic="true"><strong>{selected.label}</strong><span>{selectedOutcome ? outcomeCountText(selectedOutcome) : countText(selected.count)}{selectedOutcome?.ascertainment === "unavailable" ? "" : " observed patients"}</span>
            {selectedOutcome && <small>Whole observed cohort: {fractionText(selectedOutcome.whole_cohort_proportion)} · classified / all observed index patients</small>}</div>
        <details className="co-details" open={mode === "sankey"}><summary>Outcome color key and unavailable categories</summary><div className="co-outcome-legend" role="group" aria-label="All API outcome categories; select to inspect without hiding flows">{data.outcomes.map((row) => <button type="button" key={row.outcome_id} onClick={() => inspectOutcome(row)}><i style={{ background: outcomeColor(row.outcome_id) }} aria-hidden="true" /><span>{row.label}<small>{outcomeCountText(row)}{row.ascertainment === "unavailable" ? "" : " observed"}</small></span></button>)}</div>
        </details>
        <CohortOutcomeTable data={data} />
    </div>;
}
