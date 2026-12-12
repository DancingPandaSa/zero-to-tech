"use client";

import { useId } from "react";
import { SYMPTOM_CARDS } from "./copy.js";

function SymptomPicker({ t, answers, onCycle, disabled }) {
    return (
        <div className="gd-picker">
            <p className="gd-picker__label">{t.cardsLabel}</p>
            <ul className="gd-picker__grid">
                {SYMPTOM_CARDS.map((card) => {
                    const answer = answers[card.id] ?? "unset";
                    const { label } = card;
                    return (
                        <li key={card.id}>
                            <button type="button" className={`gd-symptom-card gd-symptom-card--${answer}`}
                                onClick={() => onCycle(card.id)} disabled={disabled}
                                aria-label={`${label}: ${answer === "unset" ? t.cardUnsetSpoken : t.cardState[answer]}`}>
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

// onViewHistory / historyOpen are optional: without them (history off) the form is exactly as before.
export default function SymptomInput({ t, message, answers, busy, canSubmit, onMessage, onCycle, onSubmit,
    onViewHistory, historyOpen = false }) {
    const inputId = useId();

    function handleSubmit(event) {
        event.preventDefault();
        if (!canSubmit) return;
        onSubmit();
    }

    return (
        <form className="gd-panel gd-input" onSubmit={handleSubmit}>
            <h2>{t.inputHeading}</h2>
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
            <SymptomPicker t={t} answers={answers} onCycle={onCycle} disabled={busy} />
            <button type="submit" className="gd-button gd-button--primary" disabled={!canSubmit}>
                {busy ? t.investigating : t.investigate}
            </button>
            {onViewHistory && (
                <button type="button" id="gd-history-toggle" className="gd-button" onClick={onViewHistory}
                    aria-expanded={historyOpen} aria-controls="gd-history">
                    {historyOpen ? t.history.hide : t.history.view}
                </button>
            )}
        </form>
    );
}
