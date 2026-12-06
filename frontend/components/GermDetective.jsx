"use client";

import { useEffect, useReducer, useRef, useState } from "react";
import { analyzeSymptoms, getCovidpredResearch, getPreventionInformation, getTestInformation } from "../lib/api.js";
import { popIn } from "../lib/motion.js";
import { buildRequest, canInvestigate, initialState, reducer } from "./germ-detective/state.js";
import { TEXT as t } from "./germ-detective/copy.js";
import { Detective } from "./Mascots.jsx";
import SymptomInput from "./germ-detective/SymptomInput.jsx";
import FollowUpQuestions from "./germ-detective/FollowUpQuestions.jsx";
import DetectedSymptoms from "./germ-detective/DetectedSymptoms.jsx";
import PredictionResults from "./germ-detective/PredictionResults.jsx";
import TriageBanner, { GeneralAdvice } from "./germ-detective/TriageBanner.jsx";
import SafetyNotice from "./germ-detective/SafetyNotice.jsx";
import { PreventionTips, TestExplorer } from "./germ-detective/KnowledgeSections.jsx";
import { DetectiveLoading, ErrorPanel } from "./germ-detective/StatusPanels.jsx";
import ResearchNotes from "./germ-detective/ResearchNotes.jsx";
import "../css/germ-detective.css";

const MOOD_BY_PHASE = { idle: "idle", investigating: "search", follow_up: "think", result: "happy", error: "oops" };

function toErrorInfo(error) {
    return { message: error.message, code: error.code ?? "UNKNOWN", requestId: error.requestId ?? null };
}

// Loads sourced reference content (tests or prevention).
function useKnowledge(loader) {
    const [state, setState] = useState({ data: null, error: null });
    useEffect(() => {
        let active = true;
        setState({ data: null, error: null });
        loader()
            .then((data) => active && setState({ data, error: null }))
            .catch((error) => active && setState({ data: null, error: toErrorInfo(error) }));
        return () => { active = false; };
    }, [loader]);
    return state;
}

export default function GermDetective() {
    const [state, dispatch] = useReducer(reducer, undefined, initialState);
    const [corrected, setCorrected] = useState(false);
    const requestCounter = useRef(0);
    const resultsRef = useRef(null);
    const tests = useKnowledge(getTestInformation);
    const prevention = useKnowledge(getPreventionInformation);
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
        <article className="germ-detective">
            <header className="gd-header">
                <Detective size={112} className="gd-header__mascot"
                    mood={result?.triage.level === "emergency" ? "idle" : MOOD_BY_PHASE[phase]} />
                <div className="gd-header__text">
                    <h2>{t.title}</h2>
                    <p className="gd-tagline">{t.tagline}</p>
                    <p className="gd-badge">🧪 {t.badge}</p>
                </div>
            </header>

            <p className="gd-visually-hidden" aria-live="polite">{announcement}</p>

            {result && (phase === "result" || phase === "follow_up") && <TriageBanner t={t} triage={result.triage} />}

            <SymptomInput t={t} message={state.message} answers={state.answers}
                busy={phase === "investigating"} canSubmit={canInvestigate(state)}
                onMessage={(message) => dispatch({ type: "SET_MESSAGE", message })}
                onCycle={(id) => dispatch({ type: "CYCLE_CARD", id })}
                onSubmit={investigate} />

            <SafetyNotice t={t} items={result?.limitations ?? t.safetyNotice} />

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
                {result?.input_notice && (phase === "follow_up" || phase === "result") && (
                    <p className="gd-input-notice" role="status">{result.input_notice}</p>
                )}
                {result && (phase === "follow_up" || phase === "result") && (
                    <DetectedSymptoms t={t} result={result} corrected={corrected}
                        onCorrect={(id, status) => { dispatch({ type: "CORRECT_SYMPTOM", id, status }); setCorrected(true); }}
                        onUpdate={investigate} />
                )}
                {phase === "result" && (
                    <>
                        <PredictionResults t={t} predictions={result.predictions} />
                        <GeneralAdvice t={t} triage={result.triage} />
                    </>
                )}
            </div>

            <TestExplorer t={t} state={tests} />
            <PreventionTips t={t} state={prevention} />
            <ResearchNotes t={t} loader={getCovidpredResearch} />

            <footer className="gd-footer">
                <p className="gd-hint">{result?.disclaimer ?? t.badge}</p>
                {phase !== "idle" && <button type="button" className="gd-button" onClick={reset}>{t.startOver}</button>}
            </footer>
        </article>
    );
}
