import { countText, fractionText, outcomeCountText } from "../../lib/cohort-outcomes.js";

export default function CohortOutcomeTable({ data }) {
    const labels = new Map(data.sankey.nodes.map((node) => [node.id, node.label]));
    return <>
        <details className="co-details"><summary>View all outcome counts and proportions as a table</summary>
            <div className="sw-table-scroll" tabIndex={0} role="region" aria-label="Cohort outcome data table"><table className="sw-table"><caption className="visually-hidden">Cohort outcome counts and proportions</caption>
                <thead><tr><th scope="col">API outcome</th><th scope="col">Observed classification</th><th scope="col">Complete count</th><th scope="col">Whole observed cohort proportion</th></tr></thead>
                <tbody>{data.outcomes.map((row) => <tr key={row.outcome_id}><th scope="row">{row.label}</th><td>{outcomeCountText(row)}</td>
                    <td>{row.ascertainment === "unavailable" ? "N/A" : countText(row.count)}</td><td>{fractionText(row.whole_cohort_proportion)}<small>classified patients / all observed index patients</small></td></tr>)}</tbody>
            </table></div>
        </details>
        <details className="co-details"><summary>View Sankey links as a table</summary>
            <p className="sw-note">Each observed patient passes through one follow-up stage and one outcome. Zero-value links carry no flow. Untested ascertainment remains unavailable; a zero observed flow is not a confirmed zero untested patients.</p>
            <div className="sw-table-scroll" tabIndex={0} role="region" aria-label="Sankey flow data table"><table className="sw-table"><caption className="visually-hidden">Sankey flows</caption>
                <thead><tr><th scope="col">From</th><th scope="col">To</th><th scope="col">Observed patients</th></tr></thead>
                <tbody>{data.sankey.links.map((link, index) => <tr key={`${link.source}-${link.target}-${index}`}><td>{labels.get(link.source)}</td><td>{labels.get(link.target)}</td><td>{countText(link.value)}</td></tr>)}</tbody>
            </table></div>
        </details>
    </>;
}
