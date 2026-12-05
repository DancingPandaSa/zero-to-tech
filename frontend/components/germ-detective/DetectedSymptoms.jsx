"use client";

import { SYMPTOM_CARDS, symptomLabel } from "./copy.js";

const STATUS_MARK = { present: "✔", absent: "✘", uncertain: "?", unknown: "·" };

// Core symptoms use the card names; red flags carry a localized label from the backend.
function labelFor(id, finding, locale) {
    const card = SYMPTOM_CARDS.find((item) => item.id === id);
    if (card) return symptomLabel(card, locale);
    return finding.label ?? id.replaceAll("_", " ");
}

// Shows what the detective read. Mentioned symptoms come first; tapping one flips it.
export default function DetectedSymptoms({ t, locale, result, corrected, onCorrect, onUpdate }) {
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
                    const label = labelFor(id, finding, locale);
                    const where = finding.source === "text" ? `${t.readFrom} “${finding.evidence}”`
                        : finding.source === "answer" ? t.fromAnswer : "";
                    return (
                        <li key={id} data-pop>
                            <button type="button" className={`gd-clue gd-clue--${finding.status}`}
                                onClick={() => onCorrect(id, finding.status)}
                                aria-label={`${label}: ${t.status[finding.status]}${where ? `, ${where}` : ""}`}>
                                <span className="gd-clue__mark" aria-hidden="true">{STATUS_MARK[finding.status]}</span>
                                <span className="gd-clue__name">{label}</span>
                                <span className="gd-clue__status" aria-hidden="true">{t.status[finding.status]}</span>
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
