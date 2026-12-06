import AnimatedNumber from "../AnimatedNumber.jsx";
import { comparisonText } from "../../lib/surveillance.js";

export default function SymptomSnapshot({ snapshot, definitions }) {
    return <section aria-labelledby="snapshot-title">
        <div className="section-heading"><h2 id="snapshot-title">Daily Symptom Snapshot</h2><p>{snapshot.date} · Visit date</p></div>
        <div className="sw-kpis">{snapshot.metrics.filter((metric) => !["COVID19", "FLU_A", "FLU_B"].includes(metric.metric_id)).map((metric) => (
            <article key={metric.metric_id} className="sw-kpi" data-metric={metric.metric_id}>
                <h3>{definitions.find((definition) => definition.metric_id === metric.metric_id)?.label}</h3>
                <p className="sw-kpi-number">{metric.count === null ? <span aria-label="Complete count unavailable">—</span> : <AnimatedNumber value={metric.count} />}</p>
                <p>{metric.count === null ? `${metric.observed_count} observed · ${metric.coverage} coverage` : "Unique patients"}</p>
                <p className="sw-comparison">{comparisonText(metric.previous_day)}</p>
            </article>
        ))}</div>
    </section>;
}
