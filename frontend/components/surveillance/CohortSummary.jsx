import KpiStrip from "../KpiStrip.jsx";
import { cohortCards, countText, fractionText } from "../../lib/cohort-outcomes.js";

export default function CohortSummary({ data }) {
    return <>
        {/* Observed counts are shown as given (countText: en-US grouping); the complete count stays separate. */}
        <KpiStrip label="Observed cohort summary" items={cohortCards(data).map(({ id, label, metric }) => ({
            id, label, value: countText(metric.observed_count), detail: "Observed patients", note: `Complete count: ${countText(metric.count)}`
        }))} />
        <p className="sw-note">Observed evidence is labelled; N/A means the complete count is unavailable. Mature follow-up is not a finalized panel. All COVID-19 positives include multiple-target detections and known positives with incomplete follow-up. COVID-19-only is a separate outcome.</p>
        <details className="co-details"><summary>Compare pathogen denominators</summary>
            <p className="sw-note">These are observed patient subsets, not individual disease probabilities. Whole-cohort proportions include all observed index patients. Finalized-test positivity uses only patients with a definitive positive or negative for that target; repeated specimens count once.</p>
            <div className="sw-table-scroll" tabIndex={0} role="region" aria-label="Pathogen numerators and denominators"><table className="sw-table"><caption className="visually-hidden">Pathogen numerators and denominators</caption>
                <thead><tr><th scope="col">Pathogen</th><th scope="col">Positive / whole observed cohort</th><th scope="col">Observed finalized-test positivity</th></tr></thead>
                <tbody>{data.pathogen_positive_patients.map((row) => <tr key={row.pathogen_id}><th scope="row">{({ COVID19: "COVID-19", FLU_A: "Influenza A", FLU_B: "Influenza B" })[row.pathogen_id]}</th>
                    <td>{fractionText(row.whole_cohort_observed_positive_proportion)}<small>observed positive patients / all observed index patients</small></td>
                    <td>{fractionText(row.observed_finalized_patient_positivity)}<small>observed positive patients / definitive-tested patients for this target</small></td>
                </tr>)}</tbody>
            </table></div>
        </details>
    </>;
}
