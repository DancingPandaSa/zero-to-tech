"use client";

import { useId } from "react";
import StatePanel from "../StatePanel.jsx";

// The Save panel under a completed result. Clicking Save is the consent; the typed text has its own box,
// unticked for every new result. Shown only when the server has history enabled (GermDetective decides).
export default function HistorySave({ t, save, retentionDays, deletionDays, hasText, onToggleText, onSave, onReanalyse }) {
    const textBoxId = useId();
    const noticeId = useId();
    const deletionId = useId();
    const describedBy = deletionDays == null ? noticeId : `${noticeId} ${deletionId}`;
    const h = t.history;
    const { phase, error } = save;
    const locked = phase === "saving" || phase === "saved";

    return (
        <section className="gd-panel gd-history-save" aria-labelledby="gd-history-save-heading">
            <h2 id="gd-history-save-heading">{h.saveHeading}</h2>
            {hasText && (
                <div className="gd-history-save__option">
                    <input type="checkbox" id={textBoxId} checked={save.saveText} disabled={locked}
                        onChange={onToggleText} />
                    <label htmlFor={textBoxId}>{h.saveText}</label>
                </div>
            )}
            <p className="gd-hint" id={noticeId}>{h.saveNotice(retentionDays)}</p>
            {deletionDays != null && <p className="gd-hint" id={deletionId}>{h.deletionNotice(deletionDays)}</p>}
            {/* aria-disabled, not disabled: a disabled button would drop keyboard focus right after the click. */}
            <button type="button" className="gd-button gd-button--primary" aria-disabled={locked}
                onClick={() => { if (!locked) onSave(); }} aria-describedby={describedBy}>
                {phase === "saving" ? h.saving : phase === "saved" ? h.saved : h.save}
            </button>
            {/* Always in the page, so screen readers announce the change from empty to "Saved…". */}
            <p className="gd-history-save__status" role="status">{phase === "saved" ? h.savedAnnouncement : ""}</p>
            {phase === "error" && (
                <div className="gd-error">
                    <StatePanel kind="error" title={h.saveError}><p>{error.message}</p></StatePanel>
                    <p className="gd-error__meta">
                        {h.errorCode}: <code>{error.code}</code>
                        {error.requestId && <> · {h.requestId}: <code>{error.requestId}</code></>}
                    </p>
                    {error.code === "RESULT_CHANGED" && (
                        <button type="button" className="gd-button" onClick={onReanalyse}>{t.update}</button>
                    )}
                </div>
            )}
        </section>
    );
}
