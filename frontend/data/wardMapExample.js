// Infection Map: a HYPOTHETICAL example for demonstration (Visual Pilot Stage 5).
// Every bed, seat and status below is invented. No real patients, no backend data.
// Status ids: covid, flu_a, flu_b (laboratory-positive), negative (occupied, no positive result), empty.

export const WARD_STATUSES = [
    { id: "covid", label: "COVID-19", mark: "C" },
    { id: "flu_a", label: "Influenza A", mark: "A" },
    { id: "flu_b", label: "Influenza B", mark: "B" },
    { id: "negative", label: "No positive result", mark: "–" },
    { id: "empty", label: "Empty", mark: "" }
];

// Compact notation keeps the layout readable: one character per bed, in order.
// C = covid, A = flu_a, B = flu_b, N = negative, . = empty
const CODES = { C: "covid", A: "flu_a", B: "flu_b", N: "negative", ".": "empty" };
const room = (id, name, beds, bedName = "Bed") => ({
    id, name,
    beds: [...beds].map((code, i) => ({ id: `${id}-${i + 1}`, name: `${bedName} ${i + 1}`, status: CODES[code] }))
});

export const wardMapExample = [
    {
        id: "emergency",
        name: "Emergency department",
        description: "Triage, resuscitation, treatment bays and isolation.",
        rooms: [
            room("ed-triage", "Triage", "NA"),
            room("ed-resus", "Resuscitation", "C."),
            room("ed-bays", "Treatment bays", "NCNAN.NB", "Bay"),
            room("ed-iso", "Isolation", "CC")
        ]
    },
    {
        id: "outpatient",
        name: "Outpatient clinic",
        description: "Consulting rooms and the waiting area.",
        rooms: [
            room("op-consult", "Consulting rooms", "NANNB.", "Room"),
            room("op-waiting", "Waiting area", "NNANN.N.CN", "Seat")
        ]
    },
    {
        id: "inpatient",
        name: "Inpatient ward",
        description: "Four shared rooms and two single isolation rooms.",
        rooms: [
            room("ip-401", "Room 401", "NNN."),
            room("ip-402", "Room 402", "NCN."),
            room("ip-403", "Room 403", "NN.."),
            room("ip-404", "Room 404", "ANNN"),
            room("ip-405", "Isolation 405", "C"),
            room("ip-406", "Isolation 406", "B")
        ]
    }
];
