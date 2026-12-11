// Virus Tracker summary per pathogen group.
// Moved unchanged from components/PathogenSummary.jsx so it can be tested without React:
// influenza A and B are pooled by adding their counts (not by averaging percentages), and
// positivity is positives / test result items, null when there were no tests.
export const pathogenGroups = [
    { id: "covid", label: "COVID-19", pathogens: ["COVID19"] },
    { id: "flu", label: "Influenza A+B", pathogens: ["FLU_A", "FLU_B"] }
];

export function summarizePathogenGroups(daily) {
    return pathogenGroups.map((group) => {
        const days = daily.map((day) => ({
            date: day.date,
            tests: group.pathogens.reduce((sum, id) => sum + day.tests[id], 0),
            positives: group.pathogens.reduce((sum, id) => sum + day.positives[id], 0)
        }));
        const total = days.reduce((sum, day) => sum + day.tests, 0);
        const positives = days.reduce((sum, day) => sum + day.positives, 0);
        return {
            ...group,
            total,
            positives,
            positivity: total ? positives / total * 100 : null,
            startDate: days[0]?.date ?? null,
            endDate: days.at(-1)?.date ?? null,
            dayCount: days.length
        };
    });
}
