// Home (Visual Pilot Stage 5): one entry per page, in navigation order (siteData.navigation ids and icons).
export const homeData = {
    title: "Germ Lab",
    dek: "Synthetic infection data, explored with care. Educational use only.",
    meta: "Five tools · Synthetic data · Not medical advice",
    rooms: [
        { id: "tracker", text: "Daily COVID-19 and influenza test results, positivity and trends." },
        { id: "detective", text: "Describe symptoms in plain English and see what the tool detects, with sourced tests and prevention." },
        { id: "map", text: "Infection distribution by ward, shown with a hypothetical example.", status: "Example data" },
        { id: "surveillance", text: "Daily patients with documented symptoms and laboratory-positive specimens in a synthetic dataset." },
        { id: "research", text: "Precomputed, versioned analyses of a synthetic surveillance dataset, with their methods and limitations." }
    ]
};

export const dashboardData = {
    eyebrow: "Virus Tracker",
    title: "COVID-19 and influenza laboratory results",
    dek: "Positive and tested result items in a synthetic laboratory dataset built for learning. Result items are not people, and positivity is not an estimate of real infection.",
    meta: "By specimen collection date · UTC+08:00 · Synthetic data"
};

export const surveillanceData = {
    eyebrow: "Symptom Watch",
    title: "Symptom and laboratory surveillance",
    dek: "Distinct patients with documented symptoms and laboratory-positive specimens in a synthetic surveillance dataset. Counts are not diagnoses or forecasts.",
    meta: "Symptoms by visit date · Laboratory results by specimen collection date · Synthetic data"
};

export const detectiveData = {
    eyebrow: "Germ Detective",
    title: "Symptom analysis for learning",
    dek: "Describe how you feel in plain English. The tool shows the symptoms it detected, any warning signs it recognised, and sourced information about tests and prevention. It is for education only and does not diagnose illness.",
    meta: "Educational · Not a diagnosis · English only"
};

export const researchData = {
    eyebrow: "Research Lab",
    title: "Synthetic surveillance research",
    dek: "Precomputed, versioned analyses of a synthetic surveillance dataset. Every result is shown with its methods, provenance, definitions and limitations.",
    meta: "Synthetic data · Phases 5.1–5.4 · Educational, not clinical"
};

export const mapData = {
    title: "Infection Map",
    dek: "Infection distribution by ward.",
    meta: "Hypothetical example · Not real patients",
    sectionTitle: "Ward map",
    noticeHeading: "Hypothetical example.",
    notice: "Every bed and result on this page is invented to show how the map works. No real patients are shown.",
    legendTitle: "Legend"
};
