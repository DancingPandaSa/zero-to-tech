"use client";
import { useState } from "react";
import { useResearch } from "./useResearch.js";
import { Cards, Select, ResearchState, ResearchChart, Table, MetricFractions } from "./Shared.jsx";
import ResearchPaper from "./Paper.jsx";
import { researchFraction } from "../../lib/research-lab.js";
export default function AnomalyLab({ catalog }) {
    const [split,setSplit]=useState("evaluation"),[scenario,setScenario]=useState("evaluation-spike"),[configuration,setConfiguration]=useState("z_w14_h2");
    const state=useResearch("anomaly",{scenario_id:scenario,configuration_id:configuration});
    return <ResearchPaper tab="anomaly" catalog={catalog} state={state}><div className="rl-filters"><Select label="Benchmark split" value={split} onChange={value => {setSplit(value);setScenario(catalog.scenarios.find(s => s.split === value).id);}} options={[{id:"evaluation",label:"Held-out evaluation"},{id:"development",label:"Development"}]} /><Select label="Scenario" value={scenario} onChange={setScenario} options={catalog.scenarios.filter(s => s.split === split).map(s => ({id:s.id,label:s.kind.replaceAll("_"," ")}))} /><Select label="Method & frozen configuration" value={configuration} onChange={setConfiguration} options={catalog.method_configurations.map(c => ({id:c.id,label:`${c.method.toUpperCase()} · ${c.id}`}))} /></div>
        <ResearchState state={state}>{d => <>
            <p className="rl-evidence"><strong>{d.scenario.split === "evaluation" ? "HELD-OUT EVALUATION" : "DEVELOPMENT"}</strong> · Seed {d.scenario.seed}{d.scenario.kind === "zero_variance" && " · This deterministic edge fixture has identical values in both splits; it is not independent random evidence."}</p>
            <Cards items={[["True positives",d.evaluation.tp],["False positives",d.evaluation.fp],["True negatives",d.evaluation.tn],["False negatives",d.evaluation.fn],["Unavailable days",d.evaluation.unavailable_days],["Evaluable days",d.evaluation.evaluable_days]]} />
            <MetricFractions evaluation={d.evaluation} />
            <p>Gold bands: ground-truth anomaly periods. Red markers: statistical detections.</p>
            <ResearchChart title="Scenario observations and historical baseline" unit={d.scenario.unit} bands={d.events} points={d.trace.map(p => ({date:p.date,value:p.value,baseline:p.baseline_mean}))} markers={d.trace.map(p => p.detected)} series={[{key:"value",label:"Complete observation",color:"var(--rl-primary)"},{key:"baseline",label:"Historical mean",color:"var(--rl-reference)"}]} />
            <ResearchChart title={`${d.configuration.method.toUpperCase()} signal & threshold`} unit={d.configuration.method === "ewma" ? "Raw signal units" : "Standardized units"} bands={d.events} points={d.trace.map(p => ({date:p.date,signal:p.signal,threshold:p.threshold}))} markers={d.trace.map(p => p.detected)} series={[{key:"signal",label:"Method signal",color:"var(--rl-primary)"},{key:"threshold",label:"Decision threshold",color:"var(--rl-threshold)"}]} />
            <Table title="Event detection and calendar delay" columns={["Event start","Event end","Detected","First detection","Delay days","Evaluable days","Unavailable days"]} rows={d.evaluation.events.map(e => [e.start_date,e.end_date,e.detected,e.first_detection_date,e.delay_calendar_days,e.evaluable_days,e.unavailable_days])} />
            <Table title="Compare all eight configurations for this scenario" columns={["Configuration","TP","FP","TN","FN","Unavailable","Precision","Recall","FPR","Event detection"]} rows={d.comparisons.map(r => [r.configuration.id,r.tp,r.fp,r.tn,r.fn,r.unavailable_days,researchFraction(r.precision),researchFraction(r.recall),researchFraction(r.false_positive_rate),researchFraction(r.event_detection_rate)])} />
            <Table title="Daily state, availability and reset audit" columns={["Date","Coverage","Signal","Threshold","Decision","Reason","Reset","State after"]} rows={d.trace.map(p => [p.date,p.coverage,p.signal,p.threshold,p.detected,p.reason,p.reset,p.state_after])} />
        </>}</ResearchState></ResearchPaper>;
}
