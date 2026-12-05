"use client";

import { useEffect, useReducer, useRef, useState } from "react";
import { analyzeSymptoms, getPreventionInformation, getTestInformation } from "../lib/api.js";
import { popIn } from "../lib/motion.js";
import { buildRequest, canInvestigate, initialState, reducer } from "./germ-detective/state.js";
import { textFor } from "./germ-detective/copy.js";
import { Detective } from "./germ-detective/mascots.jsx";
import SymptomInput from "./germ-detective/SymptomInput.jsx";
import FollowUpQuestions from "./germ-detective/FollowUpQuestions.jsx";
import DetectedSymptoms from "./germ-detective/DetectedSymptoms.jsx";
import PredictionResults from "./germ-detective/PredictionResults.jsx";
import TriageBanner, { GeneralAdvice } from "./germ-detective/TriageBanner.jsx";
import { PreventionTips, TestExplorer } from "./germ-detective/KnowledgeSections.jsx";
import { DetectiveLoading, ErrorPanel } from "./germ-detective/StatusPanels.jsx";
import "../css/germ-detective.css";

const MOOD_BY_PHASE = { idle: "idle", investigating: "search", follow_up: "think", result: "happy", error: "oops" };

function toErrorInfo(error) {
    return { message: error.message, code: error.code ?? "UNKNOWN", requestId: error.requestId ?? null };
}

// Loads sourced reference content (tests or prevention) for the current language.
function useKnowledge(loader, locale) {
    const [state, setState] = useState({ data: null, error: null });
    useEffect(() => {
        let active = true;
        setState({ data: null, error: null });
        loader(locale)
            .then((data) => active && setState({ data, error: null }))
            .catch((error) => active && setState({ data: null, error: toErrorInfo(error) }));
        return () => { active = false; };
    }, [loader, locale]);
    return state;
}

export default function GermDetective() {
    const [state, dispatch] = useReducer(reducer, "en", initialState);
    const [corrected, setCorrected] = useState(false);
    const requestCounter = useRef(0);
    const resultsRef = useRef(null);
    const t = textFor(state.locale);
    const tests = useKnowledge(getTestInformation, state.locale);
    const prevention = useKnowledge(getPreventionInformation, state.locale);
    const { result, phase } = state;

    async function investigate() {
        const requestNumber = ++requestCounter.current;
        dispatch({ type: "INVESTIGATE" });
        setCorrected(false);
        try {
            const response = await analyzeSymptoms(buildRequest(state));
            if (requestNumber === requestCounter.current) dispatch({ type: "SUCCESS", result: response });
        } catch (error) {
            if (requestNumber === requestCounter.current) dispatch({ type: "FAILURE", error: toErrorInfo(error) });
        }
    }

    function reset() {
        requestCounter.current += 1;   // ignore any response still on its way
        setCorrected(false);
        dispatch({ type: "RESET" });
    }

    // Animate only what is new: a fresh response or the loading/error panel, not a Skip.
    const animationKey = phase === "investigating" || phase === "error" ? phase : result;
    useEffect(() => {
        const animation = popIn(resultsRef.current);
        return () => animation?.revert();   // revert, not cancel: cancel leaves a half-faded inline opacity
    }, [animationKey]);

    const announcement = phase === "result" ? t.announceResult(
        Object.values(result.symptoms).filter((finding) => finding.status !== "unknown").length)
        : phase === "follow_up" ? t.announceQuestions(result.follow_up_questions.length) : "";

    return (
        <article className="germ-detective" lang={state.locale}>
            <header className="gd-header">
                <Detective size={112} className="gd-header__mascot"
                    mood={result?.triage.level === "emergency" ? "idle" : MOOD_BY_PHASE[phase]} />
                <div className="gd-header__text">
                    <h2>{t.title}</h2>
                    <p className="gd-tagline">{t.tagline}</p>
                    <p className="gd-badge">🧪 {t.badge}</p>
                </div>
                <div className="gd-lang" role="group" aria-label={t.languageLabel}>
                    {[["en", "EN"], ["zh-TW", "中文"]].map(([code, label]) => (
                        <button key={code} type="button" aria-pressed={state.locale === code}
                            onClick={() => dispatch({ type: "SET_LOCALE", locale: code })}>{label}</button>
                    ))}
                </div>
            </header>

            <p className="gd-visually-hidden" aria-live="polite">{announcement}</p>

            {result && (phase === "result" || phase === "follow_up") && <TriageBanner t={t} triage={result.triage} />}

            <SymptomInput t={t} locale={state.locale} message={state.message} answers={state.answers}
                busy={phase === "investigating"} canSubmit={canInvestigate(state)}
                onMessage={(message) => dispatch({ type: "SET_MESSAGE", message })}
                onCycle={(id) => dispatch({ type: "CYCLE_CARD", id })}
                onSubmit={investigate} />

            <div ref={resultsRef} className="gd-results">
                {phase === "investigating" && <DetectiveLoading t={t} />}
                {phase === "error" && <ErrorPanel t={t} error={state.error} onRetry={investigate} />}
                {phase === "follow_up" && (
                    <FollowUpQuestions t={t} questions={result.follow_up_questions} answers={state.answers}
                        durationDays={state.durationDays}
                        onAnswer={(id, value) => dispatch({ type: "ANSWER", id, value })}
                        onDuration={(value) => dispatch({ type: "SET_DURATION", value })}
                        onContinue={investigate} onSkip={() => dispatch({ type: "SKIP_QUESTIONS" })} />
                )}
                {result && (phase === "follow_up" || phase === "result") && (
                    <DetectedSymptoms t={t} locale={state.locale} result={result} corrected={corrected}
                        onCorrect={(id, status) => { dispatch({ type: "CORRECT_SYMPTOM", id, status }); setCorrected(true); }}
                        onUpdate={investigate} />
                )}
                {phase === "result" && (
                    <>
                        <PredictionResults t={t} locale={state.locale} predictions={result.predictions} />
                        <GeneralAdvice t={t} triage={result.triage} />
                    </>
                )}
            </div>

            <TestExplorer t={t} state={tests} />
            <PreventionTips t={t} state={prevention} />

            <footer className="gd-footer">
                {result && (
                    <details>
                        <summary>{t.limitationsHeading}</summary>
                        <ul>{result.limitations.map((item) => <li key={item}>{item}</li>)}</ul>
                    </details>
                )}
                {t.translationNote && <p className="gd-hint">{t.translationNote}</p>}
                <p className="gd-hint">{result?.disclaimer ?? t.badge}</p>
                {phase !== "idle" && <button type="button" className="gd-button" onClick={reset}>{t.startOver}</button>}
            </footer>
        </article>
    );
}
