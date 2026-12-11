"use client";
import { useState } from "react";
import { useResearch } from "./useResearch.js";
import { Cards, Select, ResearchState, ResearchChart, Table, Provenance } from "./Shared.jsx";
import { researchNumber as number } from "../../lib/research-lab.js";
export default function TimeMachine({catalog}) {
    const [series,setSeries]=useState("symptom.fever.patients"),[pathogen,setPathogen]=useState("COVID19"),[measure,setMeasure]=useState("positive_patients"),[basis,setBasis]=useState("collection"),[method,setMethod]=useState("pearson"),[mode,setMode]=useState("raw"),[lag,setLag]=useState(0);
    const state=useResearch("time-machine",{series,pathogen,measure,date_basis:basis,method,mode,lag});
    return <><p>{catalog.lag_record_count.toLocaleString("en-US")} existing lag records. Positive k pairs symptom t with laboratory t+k; negative k means laboratory observations precede symptoms.</p><div className="rl-filters">
        <Select label="Symptom & count/rate" value={series} onChange={setSeries} options={catalog.time_series ?? catalog.symptom_series} />
        <Select label="Pathogen" value={pathogen} onChange={setPathogen} options={[{id:"COVID19",label:"COVID-19"},{id:"FLU_A",label:"Influenza A"},{id:"FLU_B",label:"Influenza B"}]} />
        <Select label="Laboratory date definition" value={basis} onChange={setBasis} options={[{id:"collection",label:"Specimen collection date"},{id:"availability",label:"First result availability (observed only)"}]} />
        {basis === "collection" && <Select label="Laboratory signal" value={measure} onChange={setMeasure} options={[{id:"positive_patients",label:"Distinct positive patients"},{id:"test_positivity",label:"Definitive test-item positivity"},{id:"definitive_items",label:"Definitive test volume"}]} />}
        <Select label="Correlation method" value={method} onChange={setMethod} options={["pearson","spearman"]} />
        <Select label="Observation mode" value={mode} onChange={setMode} options={[{id:"raw",label:"Raw daily values"},{id:"trailing7",label:"Trailing seven-day mean"},{id:"difference1",label:"Adjacent-day difference"}]} />
    </div><label className="rl-slider">Calendar-day lag: {lag > 0 ? "+" : ""}{lag}<input type="range" min="-14" max="14" value={lag} onChange={e => setLag(Number(e.target.value))} /></label>
        <ResearchState state={state}>{(d,metadata) => {
            const symptomMax=Math.max(1e-12,...d.overlay.map(p => Math.abs(p.symptom ?? 0))),labMax=Math.max(1e-12,...d.overlay.map(p => Math.abs(p.laboratory ?? 0)));
            const color=pathogen === "COVID19" ? "var(--color-covid-line)" : pathogen === "FLU_A" ? "var(--color-influenza-line)" : "var(--color-influenza-b-line)";
            return <><Cards items={[[method,number(d.current[method])],["Valid calendar-aligned pairs",d.current.n_pairs],["Minimum pairs required",d.minimum_pairs],["Result status",d.current.reason ?? "Descriptive only"]]} />
                <p className="rl-evidence">{basis === "availability" ? "OBSERVED NOTIFICATIONS ONLY: first-positive target-result messages. Report-date feed completeness is unknown. Zero means no visible messages, not complete zero patients." : "Retrospectively corrected collection-date observations at the source snapshot. Symptoms use visit dates."}</p>
                <ResearchChart title="Lag-aligned time-series overlay" unit="Independent display scales: value / each series’ maximum absolute supported value. Not common units." points={d.overlay.map(p => ({date:p.date,laboratory_date:p.laboratory_date,symptom:p.symptom === null ? null : p.symptom/symptomMax,laboratory:p.laboratory === null ? null : p.laboratory/labMax}))} series={[{key:"symptom",label:d.symptom_label,color:"#286C89"},{key:"laboratory",label:d.laboratory_label,color}]} />
                <Table title="Unscaled aligned observations" columns={["Symptom date t","Lab date t+k",d.symptom_unit,d.laboratory_unit]} rows={d.overlay.map(p => [p.date,p.laboratory_date,p.symptom,p.laboratory])} />
                <ResearchChart title="Cross-correlation across every declared lag" unit="Correlation coefficient (−1 to +1)" points={d.curve.map(p => ({date:String(p.lag),value:p[method]}))} series={[{key:"value",label:method,color:"#286C89"}]} />
                <ResearchChart title="Valid observation pairs per lag" unit="Paired observations, not independent sample guarantees" points={d.curve.map(p => ({date:String(p.lag),value:p.n_pairs}))} series={[{key:"value",label:"Valid pairs",color:"var(--color-ink-muted)"}]} />
                <h3>Symptom-to-pathogen heatmap · lag {lag}</h3><p>{method} · {mode} · {basis}. Every cell includes its exact coefficient and paired n. No maximum-lag selection.</p>
                <div className="rl-heatmap" aria-label="Symptom-to-pathogen correlations">{d.heatmap.map((cell,i) => <div key={i} style={{background:cell.value === null ? "var(--color-grid)" : cell.value >= 0 ? "var(--color-sky)" : "var(--color-peach)"}}><small>{cell.symptom.replace("symptom.","")} / {cell.pathogen}</small><strong>{number(cell.value)}</strong><span>n = {cell.n_pairs}</span></div>)}</div>
                <Table title="Heatmap values and pair counts" columns={["Symptom","Pathogen","Coefficient","Paired n"]} rows={d.heatmap.map(c => [c.symptom,c.pathogen,c.value,c.n_pairs])} /><h3>Reporting delay distribution</h3><p>First-finalized collection-to-availability delay. Mean {number(d.delay_summary.mean)} hours; median {number(d.delay_summary.median)} hours; {d.delay_summary.n_available} logical target items. Shared panels are not independent patient samples. {d.right_edge_notifications} notifications extend beyond the visit period.</p>
                <div className="rl-bars">{d.delay_bins.map((bin,i) => { const n=bin.count; return <div key={i}><span>{i*12}–{(i+1)*12} h</span><meter min="0" max={d.delay_values.length} value={n} aria-label={`Delay ${i*12} to ${(i+1)*12} hours: ${n} items`} /><strong>{n} items</strong></div>; })}</div>
                <p>Equal 12-hour half-open display bins; raw source delay values and valid pairs remain in the tables.</p><Table title="All lag coefficients and pair counts" columns={["Lag","Pearson","Spearman","Paired n","Unavailable reason"]} rows={d.curve.map(p => [p.lag,p.pearson,p.spearman,p.n_pairs,p.reason ?? "Available"])} /><Provenance metadata={metadata} />
            </>;
        }}</ResearchState></>;
}
