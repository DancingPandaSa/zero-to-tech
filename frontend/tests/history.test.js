// Phase 4: saved analysis history. The reducer (every state in history-design.md section 5.2), the Save rules,
// and lib/api.js (only history calls send credentials; CSRF_FAILED refreshes once and retries once).
import { test } from "node:test";
import assert from "node:assert/strict";
import { buildSaveRequest, canOfferSave, displayedFrom, historyReducer, initialHistoryState, saveBlockedByQuestions }
    from "../components/germ-detective/historyState.js";
import { TEXT } from "../components/germ-detective/copy.js";

const run = (actions, state = initialHistoryState()) => actions.reduce(historyReducer, state);
const enabled = { type: "SESSION_LOADED", info: { status: "enabled", retention_days: 30 } };
const item = (id, extra = {}) => ({ id, created_at: "2030-01-01T09:00:00.000000Z", triage_level: "none",
    present_symptoms: ["fever"], has_message: false, ...extra });
const listOf = (...ids) => ({ type: "LIST_SUCCESS", list: { items: ids.map((id) => item(id)), total: ids.length } });
const saved = (id, replayed = false) => ({ record: item(id), csrf_token: "c".repeat(64), replayed });
const ERROR = { message: "Synthetic failure.", code: "HISTORY_UNAVAILABLE", requestId: "r1" };
const result = (questions = []) => ({
    symptoms: { fever: { status: "present", evidence: "x" }, cough: { status: "unknown" } },
    triage: { level: "none" }, duration_days: 3, measured_temp_c: null, model_status: "no_validated_model",
    follow_up_questions: questions
});

// ----- session status -----

test("history starts as checking and shows controls only when the server says enabled", () => {
    assert.equal(initialHistoryState().status, "checking");
    assert.equal(run([enabled]).status, "enabled");
    assert.equal(run([enabled]).retentionDays, 30);
    assert.equal(run([{ type: "SESSION_LOADED", info: { status: "disabled" } }]).status, "disabled");
    assert.equal(run([{ type: "SESSION_FAILED" }]).status, "unavailable");
});

test("the deletion window comes from the server and is absent when the server does not state it", () => {
    assert.equal(initialHistoryState().deletionDays, null);
    assert.equal(run([{ type: "SESSION_LOADED", info: { status: "enabled", retention_days: 30, deletion_days: 8 } }])
        .deletionDays, 8);
    assert.equal(run([enabled]).deletionDays, null);
    assert.equal(run([{ type: "SESSION_LOADED", info: { status: "disabled", deletion_days: null } }]).deletionDays, null);
});

// Phase 5: the privacy text must match history-design.md section 7.5: hidden at once, removed from the service's
// own storage (backups included) within the stated days, outside copies named as not covered, no erasure promise.
test("the deletion notice promises only what section 7.5 guarantees", () => {
    const notice = TEXT.history.deletionNotice(8);
    assert.match(notice, /disappear from your history at once/);
    assert.match(notice, /removed from this service's storage, including its backups, within 8 days/);
    assert.match(notice, /Copies outside the service, such as hosting snapshots, are not covered/);
    assert.doesNotMatch(notice, /permanent|erase|wipe|secure|forever|guarantee|cannot be recovered/i);
});

test("Save is offered only for an enabled, completed and uncorrected result", () => {
    const base = { status: "enabled", phase: "result", result: result(), corrected: false };
    assert.equal(canOfferSave(base), true);
    for (const change of [{ status: "disabled" }, { status: "unavailable" }, { status: "checking" },
        { phase: "follow_up" }, { phase: "investigating" }, { corrected: "Fever changed to No." },
        { result: result([{ id: "sore_throat" }]) }, { result: null }]) {
        assert.equal(canOfferSave({ ...base, ...change }), false, JSON.stringify(change));
    }
});

test("skipped questions explain why the result cannot be saved, instead of offering Save", () => {
    const skipped = { status: "enabled", phase: "result", result: result([{ id: "sore_throat" }]), corrected: false };
    assert.equal(saveBlockedByQuestions(skipped), true);
    assert.equal(canOfferSave(skipped), false);
    assert.equal(saveBlockedByQuestions({ ...skipped, result: result() }), false);
    assert.equal(saveBlockedByQuestions({ ...skipped, status: "disabled" }), false);
});

// ----- save -----

test("every new result gets a new idempotency key and an unticked text box", () => {
    const first = run([enabled, { type: "RESULT_SHOWN", key: "k1" }, { type: "TOGGLE_SAVE_TEXT", key: "k2" }]);
    assert.equal(first.save.saveText, true);
    const next = historyReducer(first, { type: "RESULT_SHOWN", key: "k3" });
    assert.deepEqual(next.save, { phase: "idle", key: "k3", saveText: false, recordId: null, error: null });
});

test("ticking the text box changes the key, because different content may not reuse one", () => {
    const state = run([{ type: "RESULT_SHOWN", key: "k1" }, { type: "TOGGLE_SAVE_TEXT", key: "k2" }]);
    assert.equal(state.save.key, "k2");
});

test("idle → saving → saved, and the box is locked while saving and after saving", () => {
    const saving = run([{ type: "RESULT_SHOWN", key: "k1" }, { type: "SAVE_START" }]);
    assert.equal(saving.save.phase, "saving");
    assert.equal(historyReducer(saving, { type: "TOGGLE_SAVE_TEXT", key: "k9" }), saving);
    const done = historyReducer(saving, { type: "SAVE_SUCCESS", key: "k1", saved: saved("r1") });
    assert.equal(done.save.phase, "saved");
    assert.equal(done.save.recordId, "r1");
    assert.equal(historyReducer(done, { type: "TOGGLE_SAVE_TEXT", key: "k9" }), done);
});

test("a save error keeps the key, so trying again is a safe repeat", () => {
    const failed = run([{ type: "RESULT_SHOWN", key: "k1" }, { type: "SAVE_START" },
        { type: "SAVE_FAILURE", key: "k1", error: ERROR }]);
    assert.equal(failed.save.phase, "error");
    assert.equal(failed.save.key, "k1");
    assert.deepEqual(failed.save.error, ERROR);
    assert.equal(historyReducer(failed, { type: "SAVE_START" }).save.error, null);
});

test("a reply for an earlier result does not change the current one", () => {
    const state = run([{ type: "RESULT_SHOWN", key: "old" }, { type: "SAVE_START" }, { type: "RESULT_SHOWN", key: "new" }]);
    assert.equal(historyReducer(state, { type: "SAVE_SUCCESS", key: "old", saved: saved("r1") }), state);
    assert.equal(historyReducer(state, { type: "SAVE_FAILURE", key: "old", error: ERROR }), state);
});

test("a save adds the record to an open list once; a replay does not count twice", () => {
    const open = run([enabled, { type: "RESULT_SHOWN", key: "k1" }, listOf("a")]);
    const added = historyReducer(open, { type: "SAVE_SUCCESS", key: "k1", saved: saved("b") });
    assert.deepEqual(added.list.items.map((i) => i.id), ["b", "a"]);
    assert.equal(added.list.total, 2);
    const again = historyReducer({ ...added, save: { ...added.save, phase: "saving" } },
        { type: "SAVE_SUCCESS", key: "k1", saved: saved("b", true) });
    assert.deepEqual(again.list.items.map((i) => i.id), ["b", "a"]);
    assert.equal(again.list.total, 2);
});

// ----- the section: loading, empty, list, record, error -----

test("opening the section moves focus to its heading; closing returns it to the toggle", () => {
    const open = run([{ type: "TOGGLE_OPEN" }]);
    assert.equal(open.open, true);
    assert.deepEqual(open.focus, { kind: "heading" });
    const closed = historyReducer({ ...open, focus: null }, { type: "TOGGLE_OPEN" });
    assert.equal(closed.open, false);
    assert.deepEqual(closed.focus, { kind: "toggle" });
});

test("list: loading → empty or list; error then retry", () => {
    assert.equal(run([{ type: "LIST_START" }]).list.phase, "loading");
    const empty = run([{ type: "LIST_START" }, listOf()]);
    assert.equal(empty.list.phase, "ready");
    assert.deepEqual(empty.list.items, []);
    const failed = run([{ type: "LIST_START" }, { type: "LIST_FAILURE", error: ERROR }]);
    assert.equal(failed.list.phase, "error");
    assert.equal(historyReducer(failed, { type: "LIST_START" }).list.error, null);
});

test("record: loading → ready (focus on its heading) → closed (focus back on its item)", () => {
    const loading = run([listOf("a", "b"), { type: "OPEN_RECORD", id: "a" }]);
    assert.equal(loading.record.phase, "loading");
    const ready = historyReducer(loading, { type: "RECORD_SUCCESS", record: { id: "a" } });
    assert.equal(ready.record.phase, "ready");
    assert.deepEqual(ready.focus, { kind: "record" });
    const closed = historyReducer(ready, { type: "CLOSE_RECORD" });
    assert.equal(closed.record.phase, "closed");
    assert.deepEqual(closed.focus, { kind: "item", id: "a" });
});

test("a slow record reply for an earlier click is ignored", () => {
    const state = run([{ type: "OPEN_RECORD", id: "a" }, { type: "OPEN_RECORD", id: "b" }]);
    assert.equal(historyReducer(state, { type: "RECORD_SUCCESS", record: { id: "a" } }), state);
    assert.equal(historyReducer(state, { type: "RECORD_FAILURE", id: "a", error: ERROR }), state);
    assert.equal(historyReducer(state, { type: "RECORD_FAILURE", id: "b", error: ERROR }).record.phase, "error");
});

// ----- confirmations and deletion -----

test("confirm delete moves focus to Delete; Cancel returns it to the item", () => {
    const asking = run([listOf("a"), { type: "ASK_DELETE", id: "a" }]);
    assert.deepEqual(asking.confirm, { kind: "delete", id: "a" });
    assert.deepEqual(asking.focus, { kind: "confirm" });
    const cancelled = historyReducer(asking, { type: "CANCEL_CONFIRM" });
    assert.equal(cancelled.confirm, null);
    assert.deepEqual(cancelled.focus, { kind: "item", id: "a" });
});

test("after a deletion focus goes to the next item, the previous one at the end, or the heading", () => {
    const deleteIn = (ids, id) => run([listOf(...ids), { type: "ASK_DELETE", id }, { type: "DELETE_START" },
        { type: "DELETE_SUCCESS", id, key: "k" }]);
    assert.deepEqual(deleteIn(["a", "b", "c"], "b").focus, { kind: "item", id: "c" });
    assert.deepEqual(deleteIn(["a", "b", "c"], "c").focus, { kind: "item", id: "b" });
    const last = deleteIn(["a"], "a");
    assert.deepEqual(last.focus, { kind: "heading" });
    assert.deepEqual(last.list.items, []);
    assert.equal(last.list.total, 0);
    assert.equal(last.confirm, null);
    assert.equal(last.busy, false);
});

test("deleting the record that was just saved lets the result on screen be saved again", () => {
    const state = run([{ type: "RESULT_SHOWN", key: "k1" }, { type: "SAVE_START" },
        { type: "SAVE_SUCCESS", key: "k1", saved: saved("r1") }, listOf("r1"),
        { type: "DELETE_SUCCESS", id: "r1", key: "k2" }]);
    assert.equal(state.save.phase, "idle");
    assert.equal(state.save.key, "k2");
});

test("confirm clear, then Delete all empties the list and resets Save", () => {
    const asking = run([listOf("a", "b"), { type: "RESULT_SHOWN", key: "k1" }, { type: "ASK_CLEAR" }]);
    assert.deepEqual(asking.confirm, { kind: "clear" });
    assert.deepEqual(historyReducer(asking, { type: "CANCEL_CONFIRM" }).focus, { kind: "clear" });
    const cleared = historyReducer(asking, { type: "CLEAR_SUCCESS", key: "k2" });
    assert.deepEqual(cleared.list.items, []);
    assert.equal(cleared.confirm, null);
    assert.equal(cleared.save.key, "k2");
    assert.deepEqual(cleared.focus, { kind: "heading" });
});

test("a failed deletion keeps the confirmation and shows the error", () => {
    const state = run([listOf("a"), { type: "ASK_DELETE", id: "a" }, { type: "DELETE_START" },
        { type: "MUTATION_FAILURE", error: ERROR }]);
    assert.equal(state.busy, false);
    assert.deepEqual(state.mutationError, ERROR);
    assert.deepEqual(state.confirm, { kind: "delete", id: "a" });
    assert.deepEqual(state.list.items.map((i) => i.id), ["a"]);
});

test("unknown actions are programming errors", () => {
    assert.throws(() => historyReducer(initialHistoryState(), { type: "NOPE" }), /Unknown history action/);
});

// ----- the save request -----

test("displayed mirrors the server's comparison shape and carries no evidence", () => {
    assert.deepEqual(displayedFrom(result()), {
        symptom_statuses: { fever: "present", cough: "unknown" }, triage_level: "none", duration_days: 3,
        measured_temp_c: null, model_status: "no_validated_model"
    });
    assert.ok(!JSON.stringify(displayedFrom(result())).includes("evidence"));
});

test("the save request sends the analysed request, consent and the text choice", () => {
    const analysis = { message: "Synthetic example: fever.", answers: { cough: "no" }, context: { duration_days: 3 } };
    const body = buildSaveRequest({ analysis, result: result(), key: "k1", saveText: false });
    assert.deepEqual(Object.keys(body).sort(), ["analysis", "consent", "displayed", "idempotency_key", "save_message"]);
    assert.equal(body.analysis, analysis);
    assert.equal(body.consent, true);
    assert.equal(body.save_message, false);
    assert.equal(body.idempotency_key, "k1");
    assert.equal(buildSaveRequest({ analysis, result: result(), key: "k1", saveText: true }).save_message, true);
    // Cards only, no text: nothing to save even if the box was ticked.
    assert.equal(buildSaveRequest({ analysis: { ...analysis, message: "" }, result: result(), key: "k", saveText: true })
        .save_message, false);
});

// ----- the copy -----

test("history copy never shows the 'none' triage level as reassurance on its own", () => {
    assert.match(TEXT.history.triage.none, /can miss warning signs/);
    assert.match(TEXT.history.recordNote, /not a diagnosis/);
    assert.match(TEXT.history.saveNotice(30), /30 days in this browser only/);
});

// ----- lib/api.js -----

process.env.NEXT_PUBLIC_API_URL = "http://api.test";
const api = await import("../lib/api.js");

function fakeFetch(replies) {
    const calls = [];
    globalThis.fetch = async (url, options) => {
        calls.push({ url: String(url), options });
        const [status, body] = replies.shift() ?? [200, {}];
        return new Response(status === 204 ? null : JSON.stringify(body), { status,
            headers: { "Content-Type": "application/json" } });
    };
    return calls;
}
const csrfFailure = [403, { error: { code: "CSRF_FAILED", message: "Synthetic.", request_id: "r" } }];
const session = (token) => [200, { status: "enabled", active: Boolean(token), csrf_token: token }];

test("existing calls send exactly the options they sent before: no credentials", async () => {
    const calls = fakeFetch([[200, {}], [200, {}]]);
    await api.analyzeSymptoms({ message: "m", answers: {}, context: {} });
    await api.getTestInformation();
    for (const { options } of calls) {
        assert.deepEqual(Object.keys(options).sort(), ["body", "headers", "method"]);
        assert.deepEqual(Object.keys(options.headers).sort(), ["Content-Type", "X-Request-ID"]);
    }
});

test("only the history calls include the cookie", async () => {
    const calls = fakeFetch([session(null), [200, { items: [], total: 0 }], [200, { id: "a" }]]);
    await api.getHistorySession();
    await api.listHistory(20);
    await api.getHistoryRecord("a");
    assert.deepEqual(calls.map((c) => c.options.credentials), ["include", "include", "include"]);
    assert.deepEqual(calls.map((c) => c.url), ["http://api.test/api/history/session",
        "http://api.test/api/history?limit=20", "http://api.test/api/history/a"]);
});

test("the first save sends no CSRF token; later changes send the one it returned", async () => {
    const calls = fakeFetch([session(null), [201, saved("r1")], [204, null]]);
    await api.getHistorySession();
    await api.saveAnalysis({ consent: true });
    await api.deleteHistoryRecord("r1");
    assert.equal(calls[1].options.headers["X-CSRF-Token"], undefined);
    assert.equal(calls[1].options.method, "POST");
    assert.equal(calls[2].options.headers["X-CSRF-Token"], "c".repeat(64));
    assert.equal(calls[2].options.method, "DELETE");
});

test("CSRF_FAILED refreshes the token once and retries once", async () => {
    const calls = fakeFetch([session("old".padEnd(64, "0")), csrfFailure, session("new".padEnd(64, "0")), [204, null]]);
    await api.getHistorySession();
    await api.deleteHistoryRecord("a");
    assert.deepEqual(calls.map((c) => `${c.options.method} ${new URL(c.url).pathname}`),
        ["GET /api/history/session", "DELETE /api/history/a", "GET /api/history/session", "DELETE /api/history/a"]);
    assert.equal(calls[3].options.headers["X-CSRF-Token"], "new".padEnd(64, "0"));
});

test("a second CSRF failure goes to the caller instead of looping", async () => {
    const calls = fakeFetch([session("a".repeat(64)), csrfFailure, session("b".repeat(64)), csrfFailure]);
    await api.getHistorySession();
    await assert.rejects(api.deleteHistoryRecord("x"), (error) => error.code === "CSRF_FAILED");
    assert.equal(calls.length, 4);
});

test("other errors are not retried", async () => {
    const calls = fakeFetch([[409, { error: { code: "RESULT_CHANGED", message: "Synthetic.", request_id: "r" } }]]);
    await assert.rejects(api.saveAnalysis({}), (error) => error.code === "RESULT_CHANGED" && error.status === 409);
    assert.equal(calls.length, 1);
});

test("clear forgets the token, so the next save starts a new session without one", async () => {
    const calls = fakeFetch([session("a".repeat(64)), [204, null], [201, saved("r2")]]);
    await api.getHistorySession();
    await api.clearHistory();
    await api.saveAnalysis({});
    assert.equal(calls[1].options.headers["X-CSRF-Token"], "a".repeat(64));
    assert.equal(calls[2].options.headers["X-CSRF-Token"], undefined);
});

test("record ids are encoded into the path", async () => {
    const calls = fakeFetch([[200, {}]]);
    await api.getHistoryRecord("a/../b");
    assert.equal(calls[0].url, "http://api.test/api/history/a%2F..%2Fb");
});
