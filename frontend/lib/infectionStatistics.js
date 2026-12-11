export const dashboardPathogens = [
    { id: "COVID19", title: "COVID-19" },
    { id: "FLU_A", title: "Influenza A" },
    { id: "FLU_B", title: "Influenza B" }
];

// Preserve the source collection date (UTC+08:00), independent of browser timezone.
export function summarizeInfections(results, startDate, endDate) {
    const isDate = (value) => /^\d{4}-\d{2}-\d{2}$/.test(value) &&
        Number.isFinite(Date.parse(`${value}T00:00:00Z`)) &&
        new Date(`${value}T00:00:00Z`).toISOString().slice(0, 10) === value;
    if (!isDate(startDate) || !isDate(endDate) || startDate > endDate) {
        throw new Error("Please select a valid date range.");
    }
    const ids = new Set(dashboardPathogens.map(({ id }) => id));
    const eligible = results.filter((row) => ids.has(row.pathogenId) &&
        ["Positive", "Negative"].includes(row.result));
    const firstPositive = new Map();
    for (const row of eligible) {
        if (row.result !== "Positive") continue;
        const key = `${row.patientId}:${row.pathogenId}`;
        const date = row.collectedAt.slice(0, 10);
        if (!firstPositive.has(key) || date < firstPositive.get(key).date) {
            firstPositive.set(key, { date, pathogenId: row.pathogenId });
        }
    }
    const daily = [];
    const cursor = new Date(`${startDate}T00:00:00Z`);
    while (cursor.toISOString().slice(0, 10) <= endDate) {
        daily.push({ date: cursor.toISOString().slice(0, 10), COVID19: 0, FLU_A: 0, FLU_B: 0, total: 0, tests: { COVID19: 0, FLU_A: 0, FLU_B: 0 }, positives: { COVID19: 0, FLU_A: 0, FLU_B: 0 } });
        cursor.setUTCDate(cursor.getUTCDate() + 1);
    }
    const byDate = new Map(daily.map((day) => [day.date, day]));
    for (const { date, pathogenId } of firstPositive.values()) {
        const day = byDate.get(date);
        if (day) { day[pathogenId] += 1; day.total += 1; }
    }
    for (const row of eligible) {
        const day = byDate.get(row.collectedAt.slice(0, 10));
        if (!day) continue;
        day.tests[row.pathogenId] += 1;
        if (row.result === "Positive") day.positives[row.pathogenId] += 1;
    }
    const statistics = dashboardPathogens.map((pathogen) => {
        const rows = eligible.filter((row) => row.pathogenId === pathogen.id &&
            row.collectedAt.slice(0, 10) >= startDate && row.collectedAt.slice(0, 10) <= endDate);
        const positiveTests = rows.filter((row) => row.result === "Positive").length;
        return { ...pathogen, totalTests: rows.length, positiveTests,
            positivityRate: rows.length ? positiveTests / rows.length * 100 : null,
            newCases: daily.reduce((sum, day) => sum + day[pathogen.id], 0) };
    });
    return { statistics, daily };
}
