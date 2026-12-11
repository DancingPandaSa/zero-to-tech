// Germ Detective state machine. Pure functions only, so it can be tested with node --test.
//
// idle ─INVESTIGATE→ investigating ─SUCCESS→ follow_up | result
//                                  └FAILURE→ error ─INVESTIGATE→ investigating
// follow_up ─INVESTIGATE (after answering)→ investigating;  ─SKIP→ result
// any ─RESET→ idle

export const PHASES = ["idle", "investigating", "follow_up", "result", "error"];

// Symptom cards cycle through these answers. undefined = not chosen.
const CARD_CYCLE = [undefined, "yes", "no", "not_sure"];

export function initialState() {
    return {
        phase: "idle",
        message: "",
        answers: {},
        durationDays: null,
        result: null,
        error: null
    };
}

function withAnswer(answers, id, value) {
    const next = { ...answers };
    if (value === undefined) delete next[id];
    else next[id] = value;
    return next;
}

// Correcting a detected symptom flips what the detective read: present ↔ absent; anything else becomes "yes".
export function correctedAnswer(status) {
    return status === "present" ? "no" : "yes";
}

export function reducer(state, action) {
    switch (action.type) {
        case "SET_MESSAGE":
            return { ...state, message: action.message };
        case "CYCLE_CARD": {
            const index = CARD_CYCLE.indexOf(state.answers[action.id]);
            return { ...state, answers: withAnswer(state.answers, action.id, CARD_CYCLE[(index + 1) % CARD_CYCLE.length]) };
        }
        case "ANSWER":
            return { ...state, answers: withAnswer(state.answers, action.id, action.value) };
        case "CORRECT_SYMPTOM": {
            const value = correctedAnswer(action.status);
            return { ...state, answers: withAnswer(state.answers, action.id, value) };
        }
        case "SET_DURATION": {
            const days = Number.parseInt(action.value, 10);
            return { ...state, durationDays: Number.isInteger(days) && days >= 0 && days <= 365 ? days : null };
        }
        case "INVESTIGATE":
            return { ...state, phase: "investigating", error: null };
        case "SUCCESS": {
            const { result } = action;
            const asksMore = result.follow_up_questions.length > 0 && result.triage.level !== "emergency";
            return { ...state, result, phase: asksMore ? "follow_up" : "result" };
        }
        case "SKIP_QUESTIONS":
            return { ...state, phase: "result" };
        case "FAILURE":
            return { ...state, phase: "error", error: action.error };
        case "RESET":
            return initialState();
        default:
            throw new Error(`Unknown Germ Detective action: ${action.type}`);
    }
}

export function canInvestigate(state) {
    return state.phase !== "investigating" &&
        (state.message.trim().length > 0 || Object.keys(state.answers).length > 0);
}

// The request body for POST /api/symptoms/analyze.
export function buildRequest(state) {
    return {
        message: state.message.trim(),
        answers: state.answers,
        context: { duration_days: state.durationDays }
    };
}
