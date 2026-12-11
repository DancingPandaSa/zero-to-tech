// Interface text for Germ Detective (English only, like the backend).
// Medical statements come from the backend knowledge file with their sources, not from here.

export const SYMPTOM_CARDS = [
    { id: "fever", icon: "🌡️", label: "Fever" },
    { id: "cough", icon: "😮‍💨", label: "Cough" },
    { id: "sore_throat", icon: "🫢", label: "Sore throat" },
    { id: "fatigue", icon: "😴", label: "Fatigue" },
    { id: "runny_nose", icon: "🤧", label: "Runny nose" },
    { id: "muscle_pain", icon: "💪", label: "Muscle pain" },
    { id: "headache", icon: "🤕", label: "Headache" },
    { id: "shortness_of_breath", icon: "🫁", label: "Short of breath" }
];

export const VIRUSES = [
    { id: "covid_19", mascot: "covy", label: "COVID-19", nickname: "Covy" },
    { id: "influenza_a", mascot: "fluffyA", label: "Influenza A", nickname: "Fluffy A" },
    { id: "influenza_b", mascot: "fluffyB", label: "Influenza B", nickname: "Fluffy B" }
];

export const TEST_ICONS = { antigen: "🧪", rapid: "⏱️", pcr: "🧬", multiplex: "🔬" };
export const PREVENTION_ICONS = {
    vaccine: "💉", soap: "🧼", tissue: "🤧", sponge: "🧽", window: "🪟", home: "🏠", mask: "😷"
};

export const TEXT = {
    title: "Germ Detective",
    badge: "Educational · Not a diagnosis",
    inputHeading: "Describe your symptoms",
    inputLabel: "Describe how you feel",
    inputPlaceholder: "e.g. I have a fever and cough for two days.",
    examplesLabel: "Try an example:",
    examples: ["I have a fever, cough and headache.", "I have a sore throat but no fever.",
        "My son has had a cough for two days."],
    cardsLabel: "Or tap the symptom cards (tap again to change):",
    cardState: { yes: "Yes", no: "No", not_sure: "Not sure", unset: "—" },
    cardUnsetSpoken: "not chosen",   // screen readers would read "—" as "dash" or skip it
    investigate: "Analyse symptoms",
    investigating: "Analysing…",
    startOver: "Start over",
    questionsHeading: "A few follow-up questions",
    answers: { yes: "Yes", no: "No", not_sure: "Not sure" },
    daysLabel: "Number of days",
    continue: "Continue",
    skip: "Skip and show results",
    cluesHeading: "Detected symptoms",
    cluesHint: "Select a symptom to correct it, then analyse again.",
    noClues: "No symptoms detected yet. Describe your symptoms or use the cards.",
    status: { present: "Yes", absent: "No", uncertain: "Not sure", unknown: "Not mentioned" },
    readFrom: "read from",
    fromAnswer: "from your answer",
    // Only non-default values get a tag: "self" and "current" say nothing new.
    context: { family: "Family member", other: "Someone else", past: "In the past", resolved: "Gone now" },
    duration: (days) => `Duration: ${days} day${days === 1 ? "" : "s"}`,
    temperature: (c) => `Measured temperature: ${c} °C`,
    update: "Update analysis",
    suspectsHeading: "Model estimates by virus",
    notAvailable: "Not available",
    reasons: {
        no_validated_model: "No validated model for this virus yet.",
        missing_features: "Need more clues to run the model.",
        insufficient_data: "Need more clues to run the model."
    },
    whyNoPercent: "Why is there no percentage?",
    whyNoPercentBody: [
        "We looked for open-source models that predict COVID-19 or influenza from symptoms. None met our bar: matching today's population, independent validation, a calibration check and a licence that allows use.",
        "So Germ Detective shows no percentage rather than a made-up one. An empty value means \"no result\", not \"zero chance\"."
    ],
    modelEstimate: "Model estimate",
    triageHeading: "Get medical help now",
    triageSigns: "Warning signs you described:",
    whenToGetHelp: "When to get help right away",
    testsHeading: "Test Explorer",
    testsIntro: "Tests you could talk about with a clinician. Tap a card to learn more.",
    purpose: "What it does",
    timing: "When it is used",
    limitations: "Keep in mind",
    preventionHeading: "Prevention",
    sources: "Sources",
    sourceQuote: "Source wording",
    safetyHeading: "Please read: what this tool cannot do",
    // Same four statements as backend/services/ui_text.py SAFETY_NOTICE (tests check both).
    safetyNotice: [
        "This tool can miss important symptoms, including emergency warning signs.",
        "It cannot reliably tell how urgent your situation is.",
        "Seeing no warning here does not rule out a serious condition. If you feel very unwell or are worried, contact a medical provider.",
        "It is for education and research only. It does not diagnose illness or replace a medical provider."
    ],
    loadingKnowledge: "Loading information…",
    knowledgeError: "This information could not be loaded.",
    errorHeading: "The analysis could not be completed.",
    errorCode: "Error code",
    requestId: "Request ID",
    retry: "Try again",
    announceResult: (count) => `Analysis complete. ${count} symptom${count === 1 ? "" : "s"} detected.`,
    announceQuestions: (count) => `${count} follow-up question${count === 1 ? "" : "s"}.`,
    announceCorrection: (label, answer) => `${label} changed to ${answer}. Select Update analysis to analyse again.`,
    research: {
        heading: "Research notes: why is there no percentage?",
        intro: "We tested a published COVID-19 symptom model (Zoabi et al., 2021) on the same Israeli data it was built from. It ranks people well, but its scores are not chances of infection.",
        loading: "Loading research notes…",
        error: "The research notes could not be loaded.",
        notGenerated: "The research results have not been generated on this server yet.",
        aurocHint: "AUROC: 1.0 = always ranks a positive person above a negative one, 0.5 = coin flip.",
        tiles: { paper: "Paper says", rescored: "Our re-check", later: "Later data (May–Nov 2020)" },
        calibrationHeading: "Does a score match reality?",
        calibrationIntro: (n, dates) => `Test week ${dates[0]} to ${dates[1]}, ${n.toLocaleString("en")} people. If the scores were chances, the two dots in each row would sit together.`,
        band: "Score band",
        people: "people",
        modelSaid: "Model said (average score)",
        actually: "Actually tested positive",
        showTable: "Show as a table",
        gap: "Reality ÷ score",
        seedHeading: "Retrain it 20 times, get 20 answers",
        seedIntro: (count, min, median, max) => `We retrained the model with ${count} different random seeds (nothing else changed). Test AUROC ranged from ${min} to ${max}, median ${median}. The paper reported one run: 0.90.`,
        seedAxis: "Test AUROC",
        paperMarker: "paper",
        calibrationTakeaway: (high, low) => `Good ranking (AUROC) does not make a score a probability: an average score of ${high.score.toFixed(2)} meant ${high.observedText} really tested positive, and ${low.score.toFixed(2)} meant ${low.observedText}.`,
        takeawaysHeading: "So the detective shows “Not available”",
        takeaways: [
            "The data is from Israel in March–April 2020: before vaccines and Omicron, PCR-tested people only. Even by May–November 2020 the model got worse.",
            "Symptoms of people who tested negative were often not recorded, so the model learned from biased labels.",
            "No model in this project meets the bar for showing a personal chance of infection yet."
        ],
        modelCard: "Full details: backend/models/covidpred-repro-v1/model-card.md"
    }
};
