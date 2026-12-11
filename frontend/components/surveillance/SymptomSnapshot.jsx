import KpiStrip from "../KpiStrip.jsx";
import { comparisonText } from "../../lib/surveillance.js";
import { formatNumber } from "../../lib/format.js";

// Selected-day symptom counts as a KPI strip. Wording only: counts, coverage and the previous-day
// comparison come from the API and lib/surveillance.js. An unavailable complete count is an em dash
// with an accessible name, never 0.
export default function SymptomSnapshot({ snapshot, definitions }) {
    const items = snapshot.metrics.filter((metric) => !["COVID19", "FLU_A", "FLU_B"].includes(metric.metric_id)).map((metric) => ({
        id: metric.metric_id,
        label: definitions.find((definition) => definition.metric_id === metric.metric_id)?.label,
        value: metric.count === null ? <span aria-label="Complete count unavailable">—</span> : formatNumber(metric.count),
        detail: metric.count === null ? `${metric.observed_count} observed · ${metric.coverage} coverage` : "Unique patients",
        note: comparisonText(metric.previous_day)
    }));
    return <section className="gl-panel" aria-labelledby="snapshot-title">
        <div className="section-heading"><h2 id="snapshot-title">Daily symptom snapshot</h2><p>{snapshot.date} · Visit date</p></div>
        <KpiStrip label={`Symptom counts for ${snapshot.date}`} items={items} />
    </section>;
}
