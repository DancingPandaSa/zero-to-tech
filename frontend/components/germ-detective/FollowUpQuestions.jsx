"use client";

import { useId } from "react";
import { Detective } from "../Mascots.jsx";

function YesNoQuestion({ t, question, value, onAnswer }) {
    const name = useId();
    return (
        <fieldset className="gd-question" data-pop>
            <legend className="gd-bubble">{question.text}</legend>
            <div className="gd-question__options">
                {question.options.map((option) => (
                    <label key={option} className={`gd-option ${value === option ? "is-checked" : ""}`}>
                        <input type="radio" name={name} value={option} checked={value === option}
                            onChange={() => onAnswer(question.id, option)} />
                        {t.answers[option]}
                    </label>
                ))}
            </div>
        </fieldset>
    );
}

function NumberQuestion({ t, question, value, onDuration }) {
    const inputId = useId();
    return (
        <div className="gd-question" data-pop>
            <p className="gd-bubble" id={`${inputId}-q`}>{question.text}</p>
            <label htmlFor={inputId} className="gd-question__number">
                {t.daysLabel}
                <input id={inputId} type="number" min="0" max="365" inputMode="numeric"
                    aria-describedby={`${inputId}-q`} value={value ?? ""}
                    onChange={(event) => onDuration(event.target.value)} />
            </label>
        </div>
    );
}

export default function FollowUpQuestions({ t, questions, answers, durationDays, onAnswer, onDuration, onContinue, onSkip }) {
    return (
        <section className="gd-panel gd-followup" aria-labelledby="gd-followup-heading">
            <div className="gd-followup__head">
                <Detective mood="think" size={84} />
                <h3 id="gd-followup-heading">② {t.questionsHeading}</h3>
            </div>
            <form onSubmit={(event) => { event.preventDefault(); onContinue(); }}>
                {questions.map((question) => question.kind === "number"
                    ? <NumberQuestion key={question.id} t={t} question={question} value={durationDays} onDuration={onDuration} />
                    : <YesNoQuestion key={question.id} t={t} question={question} value={answers[question.id]} onAnswer={onAnswer} />)}
                <div className="gd-actions">
                    <button type="submit" className="gd-button gd-button--primary">{t.continue}</button>
                    <button type="button" className="gd-button" onClick={onSkip}>{t.skip}</button>
                </div>
            </form>
        </section>
    );
}
