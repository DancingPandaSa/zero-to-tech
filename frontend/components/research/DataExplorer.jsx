"use client";
import { useState } from "react";
import { useResearch } from "./useResearch.js";
import { Cards, Select, ResearchState, ResearchChart, Table } from "./Shared.jsx";
import ResearchPaper from "./Paper.jsx";
import { researchNumber as number } from "../../lib/research-lab.js";

export default function DataExplorer({ catalog }) {
    const [series,setSeries] = useState("symptom.fever.patients");
    const state = useResearch("explorer", { series });
    return <ResearchPaper tab="explorer" catalog={catalog} state={state}><div className="rl-filters"><Select label="Observation series" value={series} onChange={setSeries} options={catalog.explorer_series} /></div>
        <ResearchState state={state}>{d => <>
            <Cards items={[["Unique synthetic patients",d.overview.patients],["Encounters",d.overview.encounters],["Logical laboratory items",d.overview.logical_lab_results],["Supported days in selected series",d.series.description.n_available]]} />
            <p>{d.period.visit_start} to {d.period.visit_end} · Snapshot {d.period.snapshot_at}</p>
            <ResearchChart title={d.series.label} unit={d.series.unit} points={d.dates.map((date,i) => ({ date, raw:d.series.values[i], average:d.series.rolling_average_7d[i] }))} series={[{ key:"raw",label:"Daily complete value",color:"var(--rl-primary)" },{ key:"average",label:"Trailing seven-day mean",color:"var(--rl-reference)" }]} />
            <h3>Symptom distribution</h3><p>Mean daily distinct patients on supported days, not period-unique patients. Symptoms overlap.</p>
            <div className="rl-bars">{d.symptom_distributions.map(s => <div key={s.id}><span>{s.id.split(".")[1].replaceAll("_"," ")}</span>{s.description.mean === null ? <span>N/A</span> : <meter min="0" max={Math.max(1,...d.symptom_distributions.map(x => x.description.mean ?? 0))} value={s.description.mean} aria-label={s.id} />}<strong>{number(s.description.mean)} / day · n={s.description.n_available}</strong></div>)}</div>
            <Table title="Coverage: independent symptom and laboratory feeds" columns={["Feed","Status","Calendar days"]} rows={Object.entries(d.coverage).flatMap(([feed,statuses]) => Object.entries(statuses).map(([status,n]) => [feed,status,n]))} />
            <Table title="Day-of-week patterns" columns={["Weekday","Supported n","Missing n","Mean","Median","Sample SD"]} rows={Object.entries(d.series.day_of_week).map(([day,s]) => [day,s.n_available,s.n_missing,s.mean,s.median,s.sample_standard_deviation])} />
            <Table title="Daily source measures and denominators" columns={["Date","Complete value","Numerator","Denominator","Observed evidence","Coverage / missing reason"]} rows={d.measures.map(({date,coverage,measure:m}) => [date,m.value,m.numerator,m.denominator,m.observed_count ?? m.observed_numerator,coverage+ (m.missing_reason ? ` / ${m.missing_reason}` : "")])} />
        </>}</ResearchState></ResearchPaper>;
}
