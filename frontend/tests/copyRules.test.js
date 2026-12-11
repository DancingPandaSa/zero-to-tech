import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { TEXT } from "../components/germ-detective/copy.js";
import { detectiveData } from "../data/pageData.js";

const rules = JSON.parse(readFileSync(new URL("../../docs/germ-detective/forbidden-copy.json", import.meta.url)));
const patterns = rules.patterns.map((rule) => ({ ...rule, regex: new RegExp(rule.pattern, "i") }));

// Every string in the copy, including what the text functions produce for sample input.
function strings(value) {
    if (typeof value === "string") return [value];
    if (typeof value === "function") {
        const sample = { score: 0.23, observed: 0.72, observedText: "72%", n: 100 };
        return strings(value(sample, sample, 3, 4, 5));
    }
    if (value && typeof value === "object") return Object.values(value).flatMap(strings);
    return [];
}

test("the forbidden patterns catch what they are meant to catch", () => {
    const hit = (text) => patterns.some(({ regex }) => regex.test(text));
    for (const forbidden of ["You have a 23% chance of COVID", "You probably have the flu", "We recommend a PCR test",
        "You are safe.", "No emergency detected.", "You don't need to see a doctor.", "Nothing to worry about"]) {
        assert.ok(hit(forbidden), forbidden);
    }
    assert.ok(!hit("Tests you could talk about with a clinician."));
    assert.ok(!hit("an average score of 0.23 meant 72% really tested positive"));
    assert.ok(!hit("Seeing no warning here does not rule out a serious condition."));
});

test("the safety notice states the four limits (same as backend ui_text.SAFETY_NOTICE)", () => {
    const notice = TEXT.safetyNotice.join(" ");
    for (const required of ["can miss important symptoms", "cannot reliably tell how urgent",
        "does not rule out a serious condition", "education and research only"]) {
        assert.ok(notice.includes(required), required);
    }
});

test("UI copy is English only", () => {
    const nonLatin = strings(TEXT).filter((text) => /[^\u0000-\u024f\u2000-\u2bff\u{1f000}-\u{1faff}\ufe0f\u200d°÷–—“”‘’…·]/u.test(text));
    assert.deepEqual(nonLatin, []);
});

test("UI copy uses none of the forbidden wording", () => {
    for (const text of strings(TEXT)) {
        for (const { id, regex, why } of patterns) {
            assert.ok(!regex.test(text), `${id} (${why}): "${text}"`);
        }
    }
});

test("the Germ Detective page header uses none of the forbidden wording and is English only", () => {
    for (const text of strings(detectiveData)) {
        assert.doesNotMatch(text, /[^\u0000-\u024f\u2000-\u2bff]/u, text);
        for (const { id, regex, why } of patterns) assert.ok(!regex.test(text), `${id} (${why}): "${text}"`);
    }
});
