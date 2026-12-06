"use client";

import { useMemo, useState } from "react";
import InfectionTrends from "./InfectionTrends.jsx";
import PathogenSummary from "./PathogenSummary.jsx";
import DateRangeFilter from "./DateRangeFilter.jsx";
import StatePanel from "./StatePanel.jsx";
import dataset from "../data/mockInfections.json";
import { summarizeInfections } from "../lib/infectionStatistics.js";
import "../css/bi.css";

export default function BIDashboard() {
    const [range, setRange] = useState({ startDate: "2026-11-01", endDate: dataset.meta.periodEnd });
    const valid = range.startDate && range.endDate && range.startDate <= range.endDate;
    const summary = useMemo(() => valid
        ? summarizeInfections(dataset.labResults, range.startDate, range.endDate)
        : null, [range.startDate, range.endDate, valid]);

    return (
        <article className="cartoon-card bi-dashboard">
            <div className="section-heading">
                <h2>Lab results</h2>
                <span className="cartoon-badge">🧪 Synthetic data</span>
            </div>
            <p className="bi-meta">{dataset.meta.periodStart} to {dataset.meta.periodEnd} · Based on collection date (UTC+08:00)</p>
            <DateRangeFilter {...range} minDate={dataset.meta.periodStart} maxDate={dataset.meta.periodEnd} onChange={setRange} />
            {!valid && <StatePanel kind="empty" title="No date range yet">Please select valid start and end dates.</StatePanel>}
            {summary && <>
                <PathogenSummary daily={summary.daily} />
                <InfectionTrends key={`${range.startDate}:${range.endDate}`} daily={summary.daily} />
                <details className="daily-details">
                <summary>View daily new cases</summary>
                <h3>Daily New Cases</h3>
                {!summary.statistics.some((item) => item.totalTests) && <StatePanel kind="empty" title="Nothing in the test tubes">No testing data for this period.</StatePanel>}
                {/* A focusable, labelled region so keyboard users can scroll it sideways on phones. */}
                <div className="daily-table-container" role="region" tabIndex={0} aria-labelledby="daily-cases-caption">
                    <table className="daily-table">
                        <caption id="daily-cases-caption">Daily first-positive cases (including days with zero cases)</caption>
                        <thead><tr><th scope="col">Date</th><th scope="col">COVID-19</th><th scope="col">Influenza A</th><th scope="col">Influenza B</th><th scope="col">Total*</th></tr></thead>
                        <tbody>{summary.daily.map((day) => <tr key={day.date}>
                            <th scope="row">{day.date}</th><td>{day.COVID19}</td><td>{day.FLU_A}</td><td>{day.FLU_B}</td><td>{day.total}</td>
                        </tr>)}</tbody>
                    </table>
                </div>
                <p className="bi-note">* Totals add pathogen-specific cases, not unique patients across pathogens. RSV is excluded.</p>
                </details>
            </>}
        </article>
    );
}
