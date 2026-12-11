"use client";

import { useMemo, useState } from "react";
import InfectionTrends from "./InfectionTrends.jsx";
import PathogenSummary from "./PathogenSummary.jsx";
import DateRangeFilter from "./DateRangeFilter.jsx";
import StatePanel from "./StatePanel.jsx";
import dataset from "../data/mockInfections.json";
import { summarizeInfections } from "../lib/infectionStatistics.js";
import "../css/bi.css";

// Virus Tracker body: filter, KPI strip, charts and the daily table. Range handling and every
// statistic are unchanged from the cartoon version; only markup and wording changed (Visual Pilot).
export default function BIDashboard() {
    const [range, setRange] = useState({ startDate: "2026-11-01", endDate: dataset.meta.periodEnd });
    const valid = range.startDate && range.endDate && range.startDate <= range.endDate;
    const summary = useMemo(() => valid
        ? summarizeInfections(dataset.labResults, range.startDate, range.endDate)
        : null, [range.startDate, range.endDate, valid]);

    return (
        <div className="bi-dashboard">
            <section className="gl-panel bi-filter" aria-label="Filters">
                <DateRangeFilter {...range} minDate={dataset.meta.periodStart} maxDate={dataset.meta.periodEnd} onChange={setRange} />
                <p className="gl-meta">Data available {dataset.meta.periodStart} to {dataset.meta.periodEnd}. Dates are specimen collection dates (UTC+08:00).</p>
            </section>
            {!valid && <StatePanel appearance="scientific" kind="empty" title="No date range selected">Choose a start date and an end date on or after it.</StatePanel>}
            {summary && <>
                <PathogenSummary daily={summary.daily} />
                <InfectionTrends key={`${range.startDate}:${range.endDate}`} daily={summary.daily} />
                <section className="gl-panel" aria-labelledby="daily-cases-heading">
                    <details className="daily-details">
                        <summary>Daily first-positive cases (table)</summary>
                        <h2 id="daily-cases-heading" className="bi-section-title">Daily first-positive cases</h2>
                        {!summary.statistics.some((item) => item.totalTests) && <StatePanel appearance="scientific" kind="empty" title="No test results in this period">Choose a different date range.</StatePanel>}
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
                        <p className="gl-note">* Totals add pathogen-specific cases, not unique patients across pathogens. RSV is excluded.</p>
                    </details>
                </section>
            </>}
        </div>
    );
}
