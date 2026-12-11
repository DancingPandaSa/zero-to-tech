import KpiStrip from "./KpiStrip.jsx";
import { summarizePathogenGroups } from "../lib/pathogenSummary.js";
import { formatNumber } from "../lib/format.js";
import { virusTrackerChart, virusTrackerDashes } from "../lib/chartTheme.js";

// Virus Tracker headline figures as a compact KPI strip. The numbers come from
// lib/pathogenSummary.js; this component only words and formats them. Each rate shows its
// numerator and denominator, and a period with no tests shows an em dash, never 0%.
export default function PathogenSummary({ daily }) {
    const groups = summarizePathogenGroups(daily);
    const items = groups.map((group) => ({
        id: group.id,
        label: `${group.label} positivity`,
        value: formatNumber(group.positivity, 1, "%"),
        detail: group.total
            ? `${formatNumber(group.positives)} positive of ${formatNumber(group.total)} test result items`
            : "No tests in this period",
        series: { color: virusTrackerChart[group.id], dash: virusTrackerDashes[group.id] }
    }));
    const { dayCount, startDate, endDate } = groups[0];
    items.push({
        id: "period",
        label: "Period",
        value: `${formatNumber(dayCount)} ${dayCount === 1 ? "day" : "days"}`,
        detail: `${startDate} to ${endDate}`
    });
    return <KpiStrip label="Summary for the selected period" items={items} />;
}
