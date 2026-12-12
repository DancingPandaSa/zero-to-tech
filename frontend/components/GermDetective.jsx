"use client";

import { useEffect, useReducer, useRef, useState } from "react";
import { createUuidV4 } from "../lib/uuid.js";
import { analyzeSymptoms, clearHistory, deleteHistoryRecord, getCovidpredResearch, getHistoryRecord, getHistorySession,
    getPreventionInformation, getTestInformation, listHistory, saveAnalysis } from "../lib/api.js";
import { buildRequest, canInvestigate, correctedAnswer, initialState, reducer } from "./germ-detective/state.js";
import { TEXT as t } from "./germ-detective/copy.js";
import SymptomInput from "./germ-detective/SymptomInput.jsx";
import FollowUpQuestions from "./germ-detective/FollowUpQuestions.jsx";
import DetectedSymptoms from "./germ-detective/DetectedSymptoms.jsx";
import PredictionResults from "./germ-detective/PredictionResults.jsx";
import TriageBanner, { GeneralAdvice } from "./germ-detective/TriageBanner.jsx";
import SafetyNotice from "./germ-detective/SafetyNotice.jsx";
import { PreventionTips, TestExplorer } from "./germ-detective/KnowledgeSections.jsx";
import { LoadingPanel, ErrorPanel } from "./germ-detective/StatusPanels.jsx";
import ResearchNotes from "./germ-detective/ResearchNotes.jsx";
import HistorySave from "./germ-detective/HistorySave.jsx";
import HistorySection from "./germ-detective/HistorySection.jsx";
import { buildSaveRequest, canOfferSave, historyReducer, initialHistoryState, saveBlockedByQuestions }
    from "./germ-detective/historyState.js";
import "../css/germ-detective.css";
import "../css/history.css";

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

const newKey = () => createUuidV4();

// Focus targets after history actions (confirmations, deletions, opening a record). One Germ Detective per page.
const FOCUS_IDS = { heading: "gd-history-heading", toggle: "gd-history-toggle", confirm: "gd-history-confirm",
    clear: "gd-history-clear", record: "gd-history-record-heading" };

// Saved analysis history: session check on load, then list, record, save and delete actions.
function useHistory() {
    const [history, dispatch] = useReducer(historyReducer, undefined, initialHistoryState);

    useEffect(() => {
        let active = true;
        getHistorySession()
            .then((info) => active && dispatch({ type: "SESSION_LOADED", info }))
            .catch(() => active && dispatch({ type: "SESSION_FAILED" }));
        return () => { active = false; };
    }, []);

    useEffect(() => {
        if (!history.focus) return;
        const { kind, id } = history.focus;
        document.getElementById(kind === "item" ? `gd-history-item-${id}` : FOCUS_IDS[kind])?.focus();
        dispatch({ type: "FOCUS_DONE" });
    }, [history.focus]);

    const actions = {
        async loadList() {
            dispatch({ type: "LIST_START" });
            try { dispatch({ type: "LIST_SUCCESS", list: await listHistory() }); }
            catch (error) { dispatch({ type: "LIST_FAILURE", error: toErrorInfo(error) }); }
        },
        async open(id) {
            dispatch({ type: "OPEN_RECORD", id });
            try { dispatch({ type: "RECORD_SUCCESS", record: await getHistoryRecord(id) }); }
            catch (error) { dispatch({ type: "RECORD_FAILURE", id, error: toErrorInfo(error) }); }
        },
        async remove(id) {
            dispatch({ type: "DELETE_START" });
            try { await deleteHistoryRecord(id); dispatch({ type: "DELETE_SUCCESS", id, key: newKey() }); }
            catch (error) { dispatch({ type: "MUTATION_FAILURE", error: toErrorInfo(error) }); }
        },
        async clear() {
            dispatch({ type: "DELETE_START" });
            try { await clearHistory(); dispatch({ type: "CLEAR_SUCCESS", key: newKey() }); }
            catch (error) { dispatch({ type: "MUTATION_FAILURE", error: toErrorInfo(error) }); }
        },
        async save(request) {
            const key = request.idempotency_key;          // replies for an earlier result are ignored by key
            dispatch({ type: "SAVE_START" });
            try { dispatch({ type: "SAVE_SUCCESS", key, saved: await saveAnalysis(request) }); }
            catch (error) { dispatch({ type: "SAVE_FAILURE", key, error: toErrorInfo(error) }); }
        }
    };
    return [history, dispatch, actions];
}

export default function GermDetective() {
    const [state, dispatch] = useReducer(reducer, undefined, initialState);
    // After a correction: the sentence announced to screen readers (truthy also shows "Update analysis").
    const [corrected, setCorrected] = useState(false);
    const requestCounter = useRef(0);
    const tests = useKnowledge(getTestInformation);
    const prevention = useKnowledge(getPreventionInformation);
    const [history, historyDispatch, historyActions] = useHistory();
    // The exact request behind the result on screen: Save sends this, not the form's current contents.
    const analysedRequest = useRef(null);
    const { result, phase } = state;

    async function investigate() {
        const requestNumber = ++requestCounter.current;
        const body = buildRequest(state);
        dispatch({ type: "INVESTIGATE" });
        setCorrected(false);
        try {
            const response = await analyzeSymptoms(body);
            if (requestNumber === requestCounter.current) {
                analysedRequest.current = body;
                dispatch({ type: "SUCCESS", result: response });
                historyDispatch({ type: "RESULT_SHOWN", key: newKey() });
            }
        } catch (error) {
            if (requestNumber === requestCounter.current) dispatch({ type: "FAILURE", error: toErrorInfo(error) });
        }
    }

    function reset() {
        requestCounter.current += 1;   // ignore any response still on its way
        setCorrected(false);
        dispatch({ type: "RESET" });
    }

    const historyOn = history.status === "enabled";
    const view = { status: history.status, phase, result, corrected };

    function toggleHistory() {
        if (!history.open) historyActions.loadList();
        historyDispatch({ type: "TOGGLE_OPEN" });
    }

    const announcement = corrected ? corrected : phase === "result" ? t.announceResult(
        Object.values(result.symptoms).filter((finding) => finding.status !== "unknown").length)
        : phase === "follow_up" ? t.announceQuestions(result.follow_up_questions.length) : "";

    return (
        // The page header (app/detective/page.jsx) names the tool; results appear without motion.
        <article className="germ-detective">

            <p className="gd-visually-hidden" aria-live="polite">{announcement}</p>

            {result && (phase === "result" || phase === "follow_up") && <TriageBanner t={t} triage={result.triage} />}

            <SymptomInput t={t} message={state.message} answers={state.answers}
                busy={phase === "investigating"} canSubmit={canInvestigate(state)}
                onMessage={(message) => dispatch({ type: "SET_MESSAGE", message })}
                onCycle={(id) => dispatch({ type: "CYCLE_CARD", id })}
                onSubmit={investigate}
                onViewHistory={historyOn ? toggleHistory : undefined} historyOpen={history.open} />

            <SafetyNotice t={t} items={result?.limitations ?? t.safetyNotice} />

            <div className="gd-results">
                {phase === "investigating" && <LoadingPanel t={t} />}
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
                        onCorrect={(id, status, label) => { dispatch({ type: "CORRECT_SYMPTOM", id, status });
                            setCorrected(t.announceCorrection(label, t.cardState[correctedAnswer(status)])); }}
                        onUpdate={investigate} />
                )}
                {phase === "result" && (
                    <>
                        <PredictionResults t={t} predictions={result.predictions} />
                        <GeneralAdvice t={t} triage={result.triage} />
                    </>
                )}
                {canOfferSave(view) && (
                    <HistorySave t={t} save={history.save} retentionDays={history.retentionDays}
                        deletionDays={history.deletionDays}
                        hasText={Boolean(analysedRequest.current?.message)}
                        onToggleText={() => historyDispatch({ type: "TOGGLE_SAVE_TEXT", key: newKey() })}
                        onSave={() => historyActions.save(buildSaveRequest({ analysis: analysedRequest.current, result,
                            key: history.save.key, saveText: history.save.saveText }))}
                        onReanalyse={investigate} />
                )}
                {saveBlockedByQuestions(view) && <p className="gd-hint">{t.history.needsAnswers}</p>}
            </div>

            {historyOn && (
                <HistorySection t={t} history={history} onRetryList={historyActions.loadList}
                    onOpen={historyActions.open} onRetryRecord={historyActions.open}
                    onClose={() => historyDispatch({ type: "CLOSE_RECORD" })}
                    onAskDelete={(id) => historyDispatch({ type: "ASK_DELETE", id })}
                    onAskClear={() => historyDispatch({ type: "ASK_CLEAR" })}
                    onCancel={() => historyDispatch({ type: "CANCEL_CONFIRM" })}
                    onDelete={historyActions.remove} onClear={historyActions.clear} />
            )}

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
