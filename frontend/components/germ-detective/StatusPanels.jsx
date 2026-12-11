import StatePanel from "../StatePanel.jsx";

// Loading and error states in the shared scientific panel (role status / alert comes from StatePanel).
export function LoadingPanel({ t }) {
    return <StatePanel appearance="scientific" kind="loading" title={t.investigating} />;
}

// The alert speaks the title and message only; the error code and request ID (for support) sit just below it,
// still visible and readable, but not spoken as part of the alert.
export function ErrorPanel({ t, error, onRetry }) {
    return (
        <div className="gd-error">
            <StatePanel appearance="scientific" kind="error" title={t.errorHeading}>
                <p>{error.message}</p>
            </StatePanel>
            <p className="gd-error__meta">
                {t.errorCode}: <code>{error.code}</code>
                {error.requestId && <> · {t.requestId}: <code>{error.requestId}</code></>}
            </p>
            <button type="button" className="gd-button gd-button--primary" onClick={onRetry}>{t.retry}</button>
        </div>
    );
}
