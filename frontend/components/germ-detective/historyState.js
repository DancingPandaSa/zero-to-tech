// Saved analysis history: state machine for the Save panel and the History section.
// Pure functions only (tested with node --test). Keys and times come in with the actions, never from inside.
//
// status:  checking ─SESSION_LOADED→ enabled | disabled | unavailable   (only "enabled" shows any control)
// save:    idle ─SAVE_START→ saving ─SAVE_SUCCESS→ saved
//                                    └SAVE_FAILURE→ error ─SAVE_START→ saving
//          every new result (RESULT_SHOWN) → idle, with a new idempotency key and the text box unticked
// section: closed ⇄ open;  list: idle → loading → ready | error;  record: closed → loading → ready | error
// confirm: null → delete {id} | clear → (DELETE_SUCCESS | CLEAR_SUCCESS | CANCEL_CONFIRM) → null

export function initialHistoryState() {
    return {
        status: "checking",
        retentionDays: null,
        deletionDays: null,     // days until deleted or expired data has left the service's storage (backups too)
        save: { phase: "idle", key: null, saveText: false, recordId: null, error: null },
        open: false,
        list: { phase: "idle", items: [], total: 0, error: null },
        record: { phase: "closed", id: null, data: null, error: null },
        confirm: null,
        busy: false,            // a deletion is on its way
        mutationError: null,
        focus: null             // where focus goes after the next render: {kind: "item", id} | {kind: "heading"} | …
    };
}

const freshSave = (key) => ({ phase: "idle", key, saveText: false, recordId: null, error: null });

export function historyReducer(state, action) {
    switch (action.type) {
        case "SESSION_LOADED": {
            const { info } = action;
            return { ...state, status: info.status, retentionDays: info.retention_days ?? null,
                deletionDays: info.deletion_days ?? null };
        }
        case "SESSION_FAILED":
            return { ...state, status: "unavailable" };

        case "RESULT_SHOWN":
            return { ...state, save: freshSave(action.key) };
        case "TOGGLE_SAVE_TEXT":
            // Different content needs a different key, or the server refuses it (IDEMPOTENCY_KEY_REUSED).
            if (state.save.phase === "saving" || state.save.phase === "saved") return state;
            return { ...state, save: { ...state.save, saveText: !state.save.saveText, key: action.key, error: null } };
        case "SAVE_START":
            return { ...state, save: { ...state.save, phase: "saving", error: null } };
        case "SAVE_SUCCESS": {
            if (action.key !== state.save.key) return state;                 // a reply for an earlier result
            const summary = action.saved.record;
            const items = [summary, ...state.list.items.filter((item) => item.id !== summary.id)];
            const list = state.list.phase === "ready"
                ? { ...state.list, items, total: state.list.total + (action.saved.replayed ? 0 : 1) } : state.list;
            return { ...state, save: { ...state.save, phase: "saved", recordId: summary.id }, list };
        }
        case "SAVE_FAILURE":
            if (action.key !== state.save.key) return state;
            return { ...state, save: { ...state.save, phase: "error", error: action.error } };

        case "TOGGLE_OPEN":
            return { ...state, open: !state.open, confirm: null, mutationError: null,
                focus: state.open ? { kind: "toggle" } : { kind: "heading" } };
        case "LIST_START":
            return { ...state, list: { ...state.list, phase: "loading", error: null } };
        case "LIST_SUCCESS":
            return { ...state, list: { phase: "ready", items: action.list.items, total: action.list.total, error: null } };
        case "LIST_FAILURE":
            return { ...state, list: { ...state.list, phase: "error", error: action.error } };

        case "OPEN_RECORD":
            return { ...state, record: { phase: "loading", id: action.id, data: null, error: null }, confirm: null };
        case "RECORD_SUCCESS":
            if (state.record.id !== action.record.id) return state;          // a later click won
            return { ...state, record: { ...state.record, phase: "ready", data: action.record },
                focus: { kind: "record" } };
        case "RECORD_FAILURE":
            if (state.record.id !== action.id) return state;
            return { ...state, record: { ...state.record, phase: "error", error: action.error } };
        case "CLOSE_RECORD":
            return { ...state, record: initialHistoryState().record, focus: { kind: "item", id: state.record.id } };

        case "ASK_DELETE":
            return { ...state, confirm: { kind: "delete", id: action.id }, mutationError: null, focus: { kind: "confirm" } };
        case "ASK_CLEAR":
            return { ...state, confirm: { kind: "clear" }, mutationError: null, focus: { kind: "confirm" } };
        case "CANCEL_CONFIRM": {
            const back = state.confirm?.kind === "delete" ? { kind: "item", id: state.confirm.id } : { kind: "clear" };
            return { ...state, confirm: null, focus: back };
        }
        case "DELETE_START":
            return { ...state, busy: true, mutationError: null };
        case "DELETE_SUCCESS": {
            const index = state.list.items.findIndex((item) => item.id === action.id);
            const items = state.list.items.filter((item) => item.id !== action.id);
            const next = items[Math.min(Math.max(index, 0), items.length - 1)];
            const record = state.record.id === action.id ? initialHistoryState().record : state.record;
            // If the result on screen was this record, it can be saved again.
            const save = state.save.recordId === action.id ? freshSave(action.key) : state.save;
            return { ...state, busy: false, confirm: null, record, save,
                list: { ...state.list, items, total: Math.max(state.list.total - 1, 0) },
                focus: next ? { kind: "item", id: next.id } : { kind: "heading" } };
        }
        case "CLEAR_SUCCESS":
            return { ...state, busy: false, confirm: null, record: initialHistoryState().record, save: freshSave(action.key),
                list: { phase: "ready", items: [], total: 0, error: null }, focus: { kind: "heading" } };
        case "MUTATION_FAILURE":
            return { ...state, busy: false, mutationError: action.error };
        case "FOCUS_DONE":
            return { ...state, focus: null };
        default:
            throw new Error(`Unknown history action: ${action.type}`);
    }
}

// Version 1 saves completed results only: the server re-runs the analysis and refuses open follow-up questions
// (FOLLOW_UP_PENDING), and a result that a correction has made out of date would not match (RESULT_CHANGED).
export function canOfferSave({ status, phase, result, corrected }) {
    return status === "enabled" && phase === "result" && !corrected && result?.follow_up_questions?.length === 0;
}

// Why a finished-looking result cannot be saved: questions were skipped. Shown instead of the Save panel.
export function saveBlockedByQuestions({ status, phase, result, corrected }) {
    return status === "enabled" && phase === "result" && !corrected && result?.follow_up_questions?.length > 0;
}

// What the user saw, in the server's comparison shape (backend schemas/history.py DisplayedResult).
export function displayedFrom(result) {
    return {
        symptom_statuses: Object.fromEntries(Object.entries(result.symptoms).map(([id, finding]) => [id, finding.status])),
        triage_level: result.triage.level,
        duration_days: result.duration_days,
        measured_temp_c: result.measured_temp_c,
        model_status: result.model_status
    };
}

// The POST /api/history body. `analysis` must be the exact request that produced the result on screen.
// Clicking Save is the consent; the text is sent for storage only if its own box is ticked and there is text.
export function buildSaveRequest({ analysis, result, key, saveText }) {
    return {
        analysis,
        consent: true,
        save_message: Boolean(saveText && analysis.message),
        idempotency_key: key,
        displayed: displayedFrom(result)
    };
}
