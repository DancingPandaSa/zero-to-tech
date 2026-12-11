export const homeData = {
    eyebrow: "Welcome to the lab",
    title: "GERM LAB!",
    subtitle: "Little germs. Big discoveries. Pick an experiment to start.",
    rooms: [
        { path: "/dashboard", title: "Virus Tracker", tone: "matcha",
          text: "Daily COVID-19 and influenza test results, positivity and trends." },
        { path: "/detective", title: "Germ Detective", tone: "butter",
          text: "Describe symptoms and see which clues the detective finds — plus tests, prevention and research notes." },
        { path: "/map", title: "Infection Map", tone: "sky",
          text: "Where infections show up, ward by ward. Under construction." }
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
    eyebrow: "Experiment 03",
    title: "Infection Map",
    subtitle: "Infection distribution by ward."
};
