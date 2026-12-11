"use client";
import { useState } from "react";
import { useResearch } from "./useResearch.js";
import { Cards, Select, ResearchState, ResearchChart, Table } from "./Shared.jsx";
import ResearchPaper from "./Paper.jsx";
import { researchNumber as number } from "../../lib/research-lab.js";
export default function BaselineLab({ catalog }) {
    const [series,setSeries]=useState("symptom.fever.patients"),[window,setWindow]=useState("14"),[multiplier,setMultiplier]=useState("2");
    const state=useResearch("baseline",{series,window,multiplier});
    return <ResearchPaper tab="baseline" catalog={catalog} state={state}><div className="rl-filters"><Select label="Symptom & count/rate" value={series} onChange={setSeries} options={catalog.symptom_series} /><Select label="Preceding calendar days" value={window} onChange={setWindow} options={[14,28,56]} /><Select label="SD multiplier" value={multiplier} onChange={setMultiplier} options={[2,3]} /></div>
        <ResearchState state={state}>{d => <><Cards items={[["Evaluable days",d.comparison.evaluable_days],["Unavailable days",d.comparison.unavailable_days],["Threshold exceedances",d.comparison.exceedances],["Exceedances / evaluable",`${d.comparison.proportion_numerator} / ${d.comparison.proportion_denominator} · ${d.comparison.exceedance_proportion === null ? "N/A" : (100*d.comparison.exceedance_proportion).toFixed(1)+"%"}`]]} />
            <ResearchChart title={`${d.label} · ${window}-day history · +${multiplier} SD`} unit={d.unit} points={d.points.map(p => ({date:p.date,value:p.value,mean:p.mean,upper:p.thresholds[multiplier].upper}))} markers={d.points.map(p => p.thresholds[multiplier].exceeded)} series={[{key:"value",label:"Observation",color:"var(--rl-primary)"},{key:"mean",label:"Historical mean",color:"var(--rl-reference)"},{key:"upper",label:"Upper threshold",color:"var(--rl-threshold)"}]} />
            <Table title="Baseline availability and calculations" columns={["Date","History starts","History ends","Supported / required","Median","SD","Z","Unavailable reason"]} rows={d.points.map(p => [p.date,p.history_start,p.history_end,`${p.historical_n} / ${p.required_n}`,p.median,p.sample_sd,p.z_score,p.reason ?? p.z_unavailable_reason ?? "Available"])} />
            <Table title="All 60 configurations" columns={["Series","Window","Multiplier","Exceedances","Evaluable","Unavailable"]} rows={catalog.baseline_configurations.map(c => [c.series,c.window,c.multiplier,c.exceedances,c.evaluable_days,c.unavailable_days])} /></>}</ResearchState></ResearchPaper>;
}
