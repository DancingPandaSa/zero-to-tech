"use client";

import { SYMPTOM_CARDS } from "./copy.js";

const DATE_FORMAT = new Intl.DateTimeFormat("en-GB", { dateStyle: "medium", timeStyle: "short" });

export function formatDate(iso) {
    return DATE_FORMAT.format(new Date(iso));
}

// Core symptoms use the card names; red flags carry the label stored with the record.
export function symptomLabel(id, label) {
    return SYMPTOM_CARDS.find((card) => card.id === id)?.label ?? label ?? id.replaceAll("_", " ");
}

// A saved analysis, read only: no correction controls (DetectedSymptoms has them, so it is not reused).
// Its Close and Delete buttons are the list item's own, just above it, so they are not repeated here.
export default function HistoryRecord({ t, record }) {
    const h = t.history;
    const { result, versions } = record;
    const symptoms = Object.entries(result.symptoms).filter(([, finding]) => finding.status !== "unknown");
    const versionRows = Object.entries(h.versions).filter(([key]) => versions[key] !== null && versions[key] !== undefined);

    return (
        <article className="gd-history-record" aria-labelledby="gd-history-record-heading">
            <h3 id="gd-history-record-heading" tabIndex={-1}>
                {h.savedOn} <time dateTime={record.created_at}>{formatDate(record.created_at)}</time>
            </h3>
            <p className="gd-hint">{h.recordNote}</p>

            <h4>{h.symptomsHeading}</h4>
            {symptoms.length === 0 ? <p className="gd-note">{h.noSymptoms}</p> : (
                <ul className="gd-history-record__symptoms">
                    {symptoms.map(([id, finding]) => (
                        <li key={id}>
                            <span>{symptomLabel(id, finding.label)}</span>
                            <span className="gd-history-record__status">{t.status[finding.status]}</span>
                        </li>
                    ))}
                </ul>
            )}

            <h4>{h.details}</h4>
            <dl className="gd-history-record__details">
                {[
                    [h.durationLabel, result.duration_days === null ? h.notRecorded : h.days(result.duration_days)],
                    [h.temperatureLabel, result.measured_temp_c === null ? h.notRecorded : h.celsius(result.measured_temp_c)],
                    [h.triageLabel, h.triage[result.triage.level]],
                    [h.modelLabel, h.modelStatus[versions.model_status] ?? versions.model_status],
                    [h.deletedOn, <time key="expires" dateTime={record.expires_at}>{formatDate(record.expires_at)}</time>]
                ].map(([label, value]) => (
                    <div key={label} className="gd-history-record__pair"><dt>{label}</dt><dd>{value}</dd></div>
                ))}
            </dl>

            {record.message && (
                <>
                    <h4>{h.yourText}</h4>
                    <blockquote className="gd-history-record__text">{record.message}</blockquote>
                </>
            )}

            <h4>{h.versionsHeading}</h4>
            <dl className="gd-history-record__details">
                {versionRows.map(([key, label]) => (
                    <div key={key} className="gd-history-record__pair"><dt>{label}</dt><dd>{versions[key]}</dd></div>
                ))}
            </dl>
        </article>
    );
}
