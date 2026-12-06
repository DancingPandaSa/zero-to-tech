"use client";

import { SYMPTOM_CARDS } from "./copy.js";

const STATUS_MARK = { present: "✔", absent: "✘", uncertain: "?", unknown: "·" };

// Who has it and when, as read from the text (v3). The defaults ("self", "current") are not shown.
function contextTags(finding, t) {
    return [finding.experiencer, finding.temporality]
        .filter((value) => value && value !== "self" && value !== "current")
        .map((value) => t.context[value]);
}

// Core symptoms use the card names; red flags carry a label from the backend.
function labelFor(id, finding) {
    const card = SYMPTOM_CARDS.find((item) => item.id === id);
    if (card) return card.label;
    return finding.label ?? id.replaceAll("_", " ");
}

// Shows what the detective read. Mentioned symptoms come first; tapping one flips it.
export default function DetectedSymptoms({ t, result, corrected, onCorrect, onUpdate }) {
    const entries = Object.entries(result.symptoms)
        .sort(([, a], [, b]) => (a.status === "unknown") - (b.status === "unknown"));
    const hasClues = entries.some(([, finding]) => finding.status !== "unknown");

    return (
        <section className="gd-panel gd-clues" aria-labelledby="gd-clues-heading">
            <h3 id="gd-clues-heading">③ {t.cluesHeading}</h3>
            {!hasClues && <p className="gd-note">{t.noClues}</p>}
            <p className="gd-hint">{t.cluesHint}</p>
            <ul className="gd-clue-grid">
                {entries.map(([id, finding]) => {
                    const label = labelFor(id, finding);
                    const where = finding.source === "text" ? `${t.readFrom} “${finding.evidence}”`
                        : finding.source === "answer" ? t.fromAnswer : "";
                    const tags = contextTags(finding, t);
                    return (
                        <li key={id} data-pop>
                            <button type="button" className={`gd-clue gd-clue--${finding.status}`}
                                onClick={() => onCorrect(id, finding.status)}
                                aria-label={`${label}: ${t.status[finding.status]}${tags.length ? ` (${tags.join(", ")})` : ""}${where ? `, ${where}` : ""}`}>
                                <span className="gd-clue__mark" aria-hidden="true">{STATUS_MARK[finding.status]}</span>
                                <span className="gd-clue__name">{label}</span>
                                <span className="gd-clue__status" aria-hidden="true">{t.status[finding.status]}</span>
                                {tags.length > 0 && <span className="gd-clue__tags" aria-hidden="true">
                                    {tags.map((tag) => <span key={tag} className="gd-clue__tag">{tag}</span>)}
                                </span>}
                                {where && <span className="gd-clue__where" aria-hidden="true">{where}</span>}
                            </button>
                        </li>
                    );
                })}
            </ul>
            <p className="gd-facts">
                {result.duration_days !== null && <span>{t.duration(result.duration_days)}</span>}
                {result.measured_temp_c !== null && <span>{t.temperature(result.measured_temp_c)}</span>}
            </p>
            {corrected && <button type="button" className="gd-button" onClick={onUpdate}>{t.update}</button>}
        </section>
    );
}
