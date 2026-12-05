"use client";

import { useId, useRef } from "react";
import { squash } from "../../lib/motion.js";
import { SYMPTOM_CARDS, symptomLabel } from "./copy.js";

function SymptomPicker({ t, locale, answers, onCycle, disabled }) {
    return (
        <div className="gd-picker">
            <p className="gd-picker__label">{t.cardsLabel}</p>
            <ul className="gd-picker__grid">
                {SYMPTOM_CARDS.map((card) => {
                    const answer = answers[card.id] ?? "unset";
                    const label = symptomLabel(card, locale);
                    return (
                        <li key={card.id}>
                            <button type="button" className={`gd-symptom-card gd-symptom-card--${answer}`}
                                onClick={() => onCycle(card.id)} disabled={disabled}
                                aria-label={`${label}: ${t.cardState[answer]}`}>
                                <span className="gd-symptom-card__icon" aria-hidden="true">{card.icon}</span>
                                <span className="gd-symptom-card__name">{label}</span>
                                <span className="gd-symptom-card__state" aria-hidden="true">{t.cardState[answer]}</span>
                            </button>
                        </li>
                    );
                })}
            </ul>
        </div>
    );
}

export default function SymptomInput({ t, locale, message, answers, busy, canSubmit, onMessage, onCycle, onSubmit }) {
    const inputId = useId();
    const buttonRef = useRef(null);

    function handleSubmit(event) {
        event.preventDefault();
        if (!canSubmit) return;
        squash(buttonRef.current);
        onSubmit();
    }

    return (
        <form className="gd-panel gd-input" onSubmit={handleSubmit}>
            <h3>① {t.inputHeading}</h3>
            <label htmlFor={inputId} className="gd-input__label">{t.inputLabel}</label>
            <textarea id={inputId} className="gd-input__text" rows={3} maxLength={1000}
                value={message} placeholder={t.inputPlaceholder} disabled={busy}
                onChange={(event) => onMessage(event.target.value)} />
            <div className="gd-examples">
                <span>{t.examplesLabel}</span>
                {t.examples.map((example) => (
                    <button key={example} type="button" className="gd-chip" disabled={busy}
                        onClick={() => onMessage(example)}>{example}</button>
                ))}
            </div>
            <SymptomPicker t={t} locale={locale} answers={answers} onCycle={onCycle} disabled={busy} />
            <button ref={buttonRef} type="submit" className="gd-button gd-button--primary" disabled={!canSubmit}>
                🔍 {busy ? t.investigating : t.investigate}
            </button>
        </form>
    );
}
