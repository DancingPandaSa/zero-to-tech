// Presentation only: all cohort membership, classifications and fractions come from the API.
export const outcomeColor = (id) => ({
    covid19_only: "var(--color-covid-line)", influenza_a_only: "var(--color-influenza-line)",
    influenza_b_only: "var(--color-influenza-b-line)"
}[id.replace("outcome:", "")] ?? "var(--color-ink-muted)");

export const countText = (value) => value == null ? "N/A" : value.toLocaleString("en-US");
export function fractionText(fraction) {
    const ratio = `${countText(fraction.numerator)} / ${countText(fraction.denominator)}`;
    return fraction.value == null ? `Not established (${ratio})`
        : `${(fraction.value * 100).toLocaleString("en-US", { maximumFractionDigits: 1 })}% (${ratio})`;
}
export const outcomeCountText = (outcome) => outcome.ascertainment === "unavailable" ? "Not established" : countText(outcome.observed_count);
export const cohortQuery = (scope, filters) => ({
    start_date: scope.start_date, end_date: scope.end_date, visit_type: scope.visit_type,
    selection: filters.selection, as_of: filters.as_of || scope.as_of, follow_up_days: 7
});
export function cohortCards(data) {
    return [
        { id: "total", label: "Total cohort patients", metric: data.total_cohort_patients },
        { id: "mature", label: "Mature cohort patients", metric: data.mature_cohort_patients },
        { id: "incomplete", label: "Incomplete follow-up", metric: data.incomplete_follow_up_patients },
        ...data.pathogen_positive_patients.map((metric) => ({ id: metric.pathogen_id, metric,
            label: ({ COVID19: "All COVID-19 positive patients", FLU_A: "Influenza A positive patients", FLU_B: "Influenza B positive patients" })[metric.pathogen_id] })),
        { id: "unknown", label: "Unknown / unavailable outcomes", metric: data.outcomes.find((row) => row.outcome_id === "unknown_unavailable") }
    ];
}

export function validateCohortFlows(data) {
    const { nodes, links } = data.sankey;
    const ids = new Map(nodes.map((node) => [node.id, node]));
    const ranks = { cohort: 0, follow_up: 1, outcome: 2 };
    if (ids.size !== nodes.length || nodes.filter((node) => node.layer === "cohort").length !== 1)
        throw new Error("The API flow nodes are inconsistent.");
    const incoming = new Map(nodes.map((node) => [node.id, 0]));
    const outgoing = new Map(incoming);
    for (const link of links) {
        if (!ids.has(link.source) || !ids.has(link.target) || !Number.isInteger(link.value) || link.value < 0 ||
            ranks[ids.get(link.target).layer] !== ranks[ids.get(link.source).layer] + 1)
            throw new Error("The API flow links are inconsistent.");
        outgoing.set(link.source, outgoing.get(link.source) + link.value);
        incoming.set(link.target, incoming.get(link.target) + link.value);
    }
    for (const node of nodes) {
        if (!Number.isInteger(node.observed_count) || node.observed_count < 0 ||
            (node.layer !== "cohort" && incoming.get(node.id) !== node.observed_count) ||
            (node.layer !== "outcome" && outgoing.get(node.id) !== node.observed_count))
            throw new Error("The API flow counts do not conserve patients.");
    }
    const total = data.total_cohort_patients.observed_count;
    for (const [id, metric] of [
        ["follow_up:assessable_follow_up", data.mature_cohort_patients],
        ["follow_up:incomplete_follow_up", data.incomplete_follow_up_patients],
        ["follow_up:linkage_excluded", data.linkage_excluded_patients]
    ]) if (ids.get(id)?.observed_count !== metric.observed_count) throw new Error("The API follow-up and flow counts disagree.");
    const verifyFraction = (fraction, numerator, denominator) => {
        const expected = numerator != null && denominator ? numerator / denominator : null;
        if (fraction.numerator !== numerator || fraction.denominator !== denominator ||
            (expected === null ? fraction.value !== null : !Number.isFinite(fraction.value) || Math.abs(fraction.value - expected) > 1e-12))
            throw new Error("The API numerator, denominator and proportion disagree.");
    };
    const root = nodes.find((node) => node.layer === "cohort");
    if (root.observed_count !== total || data.outcomes.reduce((sum, row) => sum + row.observed_count, 0) !== total ||
        data.mature_cohort_patients.observed_count + data.incomplete_follow_up_patients.observed_count + data.linkage_excluded_patients.observed_count !== total)
        throw new Error("The API cohort partitions are inconsistent.");
    for (const outcome of data.outcomes) {
        verifyFraction(outcome.whole_cohort_proportion, outcome.ascertainment === "unavailable" ? null : outcome.observed_count, total);
        if (outcome.ascertainment === "unavailable" && outcome.observed_count !== 0)
            throw new Error("An unavailable category cannot be presented as an established count.");
        if (ids.get(`outcome:${outcome.outcome_id}`)?.observed_count !== outcome.observed_count)
            throw new Error("The API outcome and flow counts disagree.");
    }
    for (const metric of data.pathogen_positive_patients) {
        verifyFraction(metric.whole_cohort_observed_positive_proportion, metric.observed_count, total);
        const tested = metric.observed_finalized_patient_positivity.denominator;
        if (tested < metric.observed_count || tested > total) throw new Error("The API tested denominator is inconsistent.");
        verifyFraction(metric.observed_finalized_patient_positivity, metric.observed_count, tested);
    }
    return true;
}

export function layoutCohortSankey(data) {
    validateCohortFlows(data);
    const layers = ["cohort", "follow_up", "outcome"].map((layer) => data.sankey.nodes.filter((node) => node.layer === layer && node.observed_count > 0));
    const mostNodes = Math.max(1, ...layers.map((nodes) => nodes.length));
    const height = Math.max(560, mostNodes * 72 + 80);
    const gap = 56;
    const total = data.total_cohort_patients.observed_count;
    const scale = total ? (height - 80 - (mostNodes - 1) * gap) / total : 0;
    const nodes = layers.flatMap((layer, column) => {
        const used = layer.reduce((sum, node) => sum + node.observed_count * scale, 0) + Math.max(0, layer.length - 1) * gap;
        let y = (height - used) / 2;
        return layer.map((node) => {
            const placed = { ...node, x: [20, 330, 720][column], y, height: node.observed_count * scale, width: 18 };
            y += placed.height + gap;
            return placed;
        });
    });
    const byId = new Map(nodes.map((node) => [node.id, node]));
    const from = new Map(nodes.map((node) => [node.id, node.y]));
    const to = new Map(from);
    const links = data.sankey.links.filter((link) => link.value > 0).map((link, index) => {
        const source = byId.get(link.source), target = byId.get(link.target);
        const x0 = source.x + source.width, x1 = target.x, middle = (x0 + x1) / 2;
        const y0 = from.get(link.source), y1 = to.get(link.target), thickness = link.value * scale;
        from.set(link.source, y0 + thickness); to.set(link.target, y1 + thickness);
        return { ...link, id: `flow-${index}`, thickness, sourceLabel: source.label, targetLabel: target.label,
            path: `M${x0},${y0} C${middle},${y0} ${middle},${y1} ${x1},${y1} L${x1},${y1 + thickness} C${middle},${y1 + thickness} ${middle},${y0 + thickness} ${x0},${y0 + thickness} Z` };
    });
    return { width: 1040, height, scale, nodes, links };
}

export function wrapLabel(label, limit = 27) {
    const lines = [""];
    for (const word of label.split(" ")) {
        const last = lines.length - 1;
        if (lines[last] && lines[last].length + word.length + 1 > limit) lines.push(word);
        else lines[last] += `${lines[last] ? " " : ""}${word}`;
    }
    return lines;
}
