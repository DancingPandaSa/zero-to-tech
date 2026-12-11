import { symptomSeries, formatCount } from "../../lib/surveillance.js";

export default function SymptomDistribution({ data }) {
    const rows = [...data.distribution].sort((a, b) => (b.count ?? b.observed_count) - (a.count ?? a.observed_count));
    const max = Math.max(1, ...rows.map((row) => row.count ?? row.observed_count));
    return <section className="gl-panel" aria-labelledby="distribution-title">
        <div className="section-heading"><h2 id="distribution-title">Daily symptom distribution</h2><p>{data.selected_date} · Visit date</p></div>
        <p className="sw-note">Distinct patients per symptom. A patient can appear in multiple bars; do not add the bars to obtain a patient total.</p>
        <div className="sw-bars">{rows.map((row) => {
            const series = symptomSeries.find((item) => item.id === row.metric_id);
            const value = row.count ?? row.observed_count;
            const label = row.count === null ? `${value} observed; complete count unavailable (${row.coverage})` : `${value} ${value === 1 ? "patient" : "patients"}`;
            return <div className="sw-bar-row" key={row.metric_id}>
                <span>{series.label}</span>
                <div className="sw-bar-track" role="img" aria-label={`${series.label}: ${label}`}><span style={{ width: `${value / max * 100}%`, background: series.color }} /></div>
                <strong>{row.count === null ? `${value} observed` : value}</strong>
            </div>;
        })}</div>
        {rows.some((row) => row.count === null) && <p className="sw-note">Bars show observed evidence only for incomplete coverage. Complete totals are unavailable.</p>}
        <details><summary>View symptom counts as a table</summary><div className="sw-table-scroll" tabIndex={0} role="region" aria-label="Symptom distribution table"><table className="sw-table"><caption className="visually-hidden">Symptom distribution</caption>
            <thead><tr><th scope="col">Symptom</th><th scope="col">Complete count</th><th scope="col">Observed patients</th><th scope="col">Coverage</th></tr></thead>
            <tbody>{rows.map((row) => <tr key={row.metric_id}><th scope="row">{symptomSeries.find((item) => item.id === row.metric_id).label}</th><td>{formatCount(row.count)}</td><td>{row.observed_count}</td><td>{row.coverage}</td></tr>)}</tbody>
        </table></div></details>
    </section>;
}
