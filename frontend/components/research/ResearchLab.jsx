"use client";
import { useState } from "react";
import dynamic from "next/dynamic";
import { useResearch } from "./useResearch.js";
import { ResearchState, ResearchSection } from "./Shared.jsx";
import "../../css/research-lab.css";
const Explorer=dynamic(() => import("./DataExplorer.jsx"));
const Baseline=dynamic(() => import("./BaselineLab.jsx"));
const Time=dynamic(() => import("./TimeMachine.jsx"));
const Anomaly=dynamic(() => import("./AnomalyLab.jsx"));
const SECTIONS=[["explorer","Data Explorer",Explorer],["baseline","Baseline Lab",Baseline],["time-machine","Time Machine",Time],["anomaly","Anomaly Lab",Anomaly]];
export default function ResearchLab() {
    const [section,setSection]=useState("explorer");
    const state=useResearch("catalog");
    const Current=SECTIONS.find(s => s[0] === section)[2];
    return <div className="research-lab">
        <aside className="rl-notice" aria-label="Research limitations"><strong>Research, with limits.</strong> Synthetic educational data only. This is not a validated clinical prediction, forecasting or outbreak early-warning system.</aside>
        <nav className="rl-tabs" aria-label="Research sections">{SECTIONS.map(([id,label]) => <button type="button" key={id} aria-pressed={section === id} onClick={() => setSection(id)}>{label}</button>)}</nav>
        <ResearchState state={state}>{catalog => <section className="cartoon-card rl-section" aria-label={SECTIONS.find(s => s[0] === section)[1]}><h2>{SECTIONS.find(s => s[0] === section)[1]}</h2><ResearchSection available={catalog.section_availability?.[section]}><Current key={section} catalog={catalog} /></ResearchSection></section>}</ResearchState>
    </div>;
}
