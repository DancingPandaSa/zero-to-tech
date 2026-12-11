import { test } from "node:test";
import assert from "node:assert/strict";
import { buildRequest, canInvestigate, correctedAnswer, initialState, reducer } from "../components/germ-detective/state.js";
import { TEXT } from "../components/germ-detective/copy.js";

const run = (actions, state = initialState()) => actions.reduce(reducer, state);
const result = (questions = [], level = "none") =>
    ({ follow_up_questions: questions, triage: { level } });

test("symptom cards cycle yes → no → not sure → unset", () => {
    const states = [1, 2, 3, 4].map((n) => run(Array(n).fill({ type: "CYCLE_CARD", id: "fever" })));
    assert.deepEqual(states.map((s) => s.answers.fever), ["yes", "no", "not_sure", undefined]);
    assert.equal("fever" in states[3].answers, false);
});

test("investigating needs a message or a chosen card", () => {
    assert.equal(canInvestigate(initialState()), false);
    assert.equal(canInvestigate(run([{ type: "SET_MESSAGE", message: "  " }])), false);
    assert.equal(canInvestigate(run([{ type: "SET_MESSAGE", message: "cough" }])), true);
    assert.equal(canInvestigate(run([{ type: "CYCLE_CARD", id: "cough" }])), true);
    assert.equal(canInvestigate(run([{ type: "SET_MESSAGE", message: "cough" }, { type: "INVESTIGATE" }])), false);
});

test("questions lead to follow_up; none lead to result", () => {
    assert.equal(run([{ type: "INVESTIGATE" }, { type: "SUCCESS", result: result([{ id: "fever" }]) }]).phase, "follow_up");
    assert.equal(run([{ type: "INVESTIGATE" }, { type: "SUCCESS", result: result() }]).phase, "result");
});

test("an emergency always goes straight to the result", () => {
    const state = run([{ type: "SUCCESS", result: result([{ id: "fever" }], "emergency") }]);
    assert.equal(state.phase, "result");
});

test("skipping questions shows the result; reset starts over", () => {
    const asked = run([{ type: "SUCCESS", result: result([{ id: "fever" }]) }]);
    assert.equal(reducer(asked, { type: "SKIP_QUESTIONS" }).phase, "result");
    const reset = reducer(asked, { type: "RESET" });
    assert.equal(reset.phase, "idle");
    assert.equal(reset.result, null);
});

test("correcting a detected symptom flips it", () => {
    const state = run([{ type: "CORRECT_SYMPTOM", id: "fever", status: "present" },
        { type: "CORRECT_SYMPTOM", id: "cough", status: "absent" },
        { type: "CORRECT_SYMPTOM", id: "headache", status: "unknown" }]);
    assert.deepEqual(state.answers, { fever: "no", cough: "yes", headache: "yes" });
});

test("a correction is announced with the answer the reducer stores", () => {
    for (const status of ["present", "absent", "uncertain", "unknown"]) {
        const stored = run([{ type: "CORRECT_SYMPTOM", id: "fever", status }]).answers.fever;
        assert.equal(correctedAnswer(status), stored, status);
    }
    assert.equal(TEXT.announceCorrection("Fever", TEXT.cardState[correctedAnswer("present")]),
        "Fever changed to No. Select Update analysis to analyse again.");
    assert.ok(TEXT.announceCorrection("Fever", "No").includes(TEXT.update), "names the button the user must press");
});

test("duration accepts whole days from 0 to 365 only", () => {
    const set = (value) => run([{ type: "SET_DURATION", value }]).durationDays;
    assert.equal(set("3"), 3);
    assert.equal(set("0"), 0);
    assert.equal(set(""), null);
    assert.equal(set("-1"), null);
    assert.equal(set("400"), null);
});

test("failure keeps the error; investigating again clears it", () => {
    const failed = run([{ type: "INVESTIGATE" }, { type: "FAILURE", error: { message: "x" } }]);
    assert.equal(failed.phase, "error");
    assert.equal(reducer(failed, { type: "INVESTIGATE" }).error, null);
});

test("request body matches the backend contract", () => {
    const state = run([{ type: "SET_MESSAGE", message: " I have a cough " },
        { type: "ANSWER", id: "fever", value: "not_sure" }, { type: "SET_DURATION", value: "2" }]);
    assert.deepEqual(buildRequest(state), {
        message: "I have a cough",
        answers: { fever: "not_sure" }, context: { duration_days: 2 }
    });
});

test("unknown actions fail loudly", () => {
    assert.throws(() => reducer(initialState(), { type: "NOPE" }), /Unknown Germ Detective action/);
});
