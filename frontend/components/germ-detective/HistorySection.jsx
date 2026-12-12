"use client";

import StatePanel from "../StatePanel.jsx";
import HistoryRecord, { formatDate, symptomLabel } from "./HistoryRecord.jsx";

function ErrorBlock({ t, title, error, onRetry }) {
    const h = t.history;
    return (
        <div className="gd-error">
            <StatePanel kind="error" title={title}><p>{error.message}</p></StatePanel>
            <p className="gd-error__meta">
                {h.errorCode}: <code>{error.code}</code>
                {error.requestId && <> · {h.requestId}: <code>{error.requestId}</code></>}
            </p>
            {onRetry && <button type="button" className="gd-button" onClick={onRetry}>{h.retry}</button>}
        </div>
    );
}

// An inline confirmation: focus moves to the destructive button (GermDetective's focus effect).
function Confirm({ t, question, action, busy, onConfirm, onCancel }) {
    return (
        <div className="gd-history-confirm" role="group" aria-label={question}>
            <p>{question}</p>
            <div className="gd-actions">
                <button type="button" id="gd-history-confirm" className="gd-button gd-history-danger"
                    aria-disabled={busy} onClick={() => { if (!busy) onConfirm(); }}>{action}</button>
                <button type="button" className="gd-button" onClick={onCancel}>{t.history.cancel}</button>
            </div>
        </div>
    );
}

function Summary({ t, item }) {
    const h = t.history;
    const names = item.present_symptoms.map((id) => symptomLabel(id));
    return (
        <span className="gd-history-item__summary">
            <time dateTime={item.created_at}>{formatDate(item.created_at)}</time>
            <span>{names.length ? names.join(", ") : h.noSymptoms}</span>
            {item.triage_level === "emergency" && <span className="gd-history-tag">{h.triage.emergency}</span>}
            {item.has_message && <span className="gd-history-tag">{h.textSaved}</span>}
        </span>
    );
}

// "Your saved analyses": in-page, under the results; the current analysis stays on screen.
// Always mounted while history is enabled, so the toggle's aria-controls points at it; `hidden` when closed.
export default function HistorySection({ t, history, onRetryList, onOpen, onRetryRecord, onClose, onAskDelete,
    onAskClear, onCancel, onDelete, onClear }) {
    const h = t.history;
    const { list, record, confirm, busy, mutationError } = history;
    const days = history.retentionDays;

    return (
        <section id="gd-history" className="gd-panel gd-history" aria-labelledby="gd-history-heading"
            hidden={!history.open}>
            <h2 id="gd-history-heading" tabIndex={-1}>{h.heading}</h2>

            {list.phase === "loading" && <StatePanel kind="loading" title={h.loading} />}
            {list.phase === "error" && <ErrorBlock t={t} title={h.listError} error={list.error} onRetry={onRetryList} />}
            {list.phase === "ready" && list.items.length === 0 && <StatePanel kind="empty" title={h.empty(days)} />}

            {list.phase === "ready" && list.items.length > 0 && (
                <>
                    <p className="gd-hint">{h.count(list.total)}</p>
                    <ul className="gd-history-list">
                        {list.items.map((item) => (
                            <li key={item.id} className="gd-history-item">
                                <Summary t={t} item={item} />
                                <div className="gd-actions">
                                    <button type="button" id={`gd-history-item-${item.id}`} className="gd-button"
                                        aria-expanded={record.id === item.id}
                                        onClick={() => (record.id === item.id ? onClose() : onOpen(item.id))}>
                                        {record.id === item.id ? h.close : h.open}
                                    </button>
                                    <button type="button" className="gd-button" onClick={() => onAskDelete(item.id)}>
                                        {h.delete}
                                    </button>
                                </div>
                                {confirm?.kind === "delete" && confirm.id === item.id && (
                                    <Confirm t={t} question={h.confirmDelete} action={h.delete} busy={busy}
                                        onConfirm={() => onDelete(item.id)} onCancel={onCancel} />
                                )}
                                {record.id === item.id && record.phase === "loading" &&
                                    <StatePanel kind="loading" title={h.loading} />}
                                {record.id === item.id && record.phase === "error" &&
                                    <ErrorBlock t={t} title={h.recordError} error={record.error} onRetry={() => onRetryRecord(item.id)} />}
                                {record.id === item.id && record.phase === "ready" && (
                                    <HistoryRecord t={t} record={record.data} />
                                )}
                            </li>
                        ))}
                    </ul>
                    {confirm?.kind === "clear" ? (
                        <Confirm t={t} question={h.confirmClear} action={h.deleteAll} busy={busy}
                            onConfirm={onClear} onCancel={onCancel} />
                    ) : (
                        <button type="button" id="gd-history-clear" className="gd-button" onClick={onAskClear}>
                            {h.deleteAll}
                        </button>
                    )}
                </>
            )}
            {mutationError && <ErrorBlock t={t} title={h.deleteError} error={mutationError} />}
            {list.phase === "ready" && history.deletionDays != null &&
                <p className="gd-hint">{h.deletionNotice(history.deletionDays)}</p>}
        </section>
    );
}
