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
    eyebrow: "Experiment 01",
    title: "Virus Tracker",
    subtitle: "Follow Covy (COVID-19) and the Fluffy twins (influenza A and B) through the synthetic test results."
};

export const detectiveData = {
    eyebrow: "Experiment 02",
    title: "Germ Detective",
    subtitle: "Every symptom is a clue. Educational only, never a diagnosis."
};

export const mapData = {
    eyebrow: "Experiment 03",
    title: "Infection Map",
    subtitle: "Infection distribution by ward."
};
