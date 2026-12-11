// Research Lab copy for the paper layout (Visual Pilot Stage 4).
// Definitions, limitations and provenance are NOT written here: they come verbatim from the API
// metadata (backend/services/research_lab_service.py). Abstract and Methods reuse sentences the tabs
// already showed, plus the Data Explorer text from the approved "Final" mockup. Reproducibility names the
// documented offline check for each phase (docs/surveillance/phase-5.6-review.md).

export const paperSections = [
    ["abstract", "Abstract"],
    ["methods", "Methods"],
    ["provenance", "Data provenance"],
    ["results", "Results"],
    ["definitions", "Definitions"],
    ["reproducibility", "Reproducibility"],
    ["limitations", "Limitations"]
];

export const researchCopy = {
    contents: `Contents · ${paperSections.length} sections`,
    loading: "Loading research results…",
    metadataPending: "Shown when the results have loaded.",
    provenanceLabels: { phase: "Phase", version: "Version", availability: "Availability", artifact: "Artifact", sha256: "SHA-256" },
    reproducibilityLabels: { check: "Regenerate and verify", where: "Run from", request: "Request ID" },
    checkNote: "Regenerates every declared artifact in memory and compares it with the stored bytes; writes nothing."
};

// One entry per tab. abstract/methods may use the catalog for counts the tab already displayed.
export const tabCopy = {
    explorer: {
        check: "python -m research.surveillance --check",
        abstract: () => ["Describes the synthetic dataset before any modelling: daily patient, symptom, test-volume and positivity series, their coverage and their day-of-week patterns."],
        methods: () => ["For each series the API returns the daily complete value, a strict trailing seven-day mean, supported weekday summaries, feed coverage and the original denominators. Nothing is fitted or recalculated in the browser; the page draws the values the API returns."]
    },
    baseline: {
        check: "python -m research.baselines --check",
        abstract: (catalog) => [`All ${catalog.baseline_configurations.length} experimental configurations remain accessible. None is a preferred clinical threshold.`],
        methods: () => ["Preceding dates only. Every historical day must be supported. Threshold exceedances are not confirmed outbreaks."]
    },
    "time-machine": {
        check: "python -m research.leadlag --check",
        abstract: (catalog) => [`${catalog.lag_record_count.toLocaleString("en-US")} existing lag records. Positive k pairs symptom t with laboratory t+k; negative k means laboratory observations precede symptoms.`],
        methods: () => ["Pearson and Spearman coefficients are shown for every declared lag from −14 to +14 calendar days, each with its paired n. No maximum-lag selection."]
    },
    anomaly: {
        check: "python -m research.anomalies --check",
        abstract: (catalog) => [`${catalog.scenarios.length} frozen scenarios · ${catalog.method_configurations.length} prespecified configurations. Benchmark ground truth is synthetic arithmetic intervention, not clinical outbreak labels.`],
        methods: () => ["No tuning or regeneration is performed. Null decisions are excluded from TP/FP/TN/FN. Event detection uses the inclusive labelled interval, with no grace period."]
    }
};
