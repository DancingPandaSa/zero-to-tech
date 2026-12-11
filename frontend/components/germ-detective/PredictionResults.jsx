"use client";

import { VIRUSES } from "./copy.js";
import { formatNumber } from "../../lib/format.js";

// A value is drawn only when the backend returns one from an approved model.
// null never becomes an empty bar, because an empty bar reads as "0%".
function SuspectCard({ t, virus, prediction }) {
    const name = virus.label;
    const hasValue = prediction.status === "ok" && typeof prediction.value === "number";
    return (
        <li className="gd-suspect">
            <h3>{name}</h3>
            {hasValue ? (
                <div className="gd-meter">
                    <p className="gd-meter__label">{t.modelEstimate}</p>
                    <p className="gd-meter__value">{formatNumber(prediction.value * 100, 0, "%")}</p>
                    <div className="gd-meter__track" aria-hidden="true">
                        <div className="gd-meter__fill" style={{ width: `${prediction.value * 100}%` }} />
                    </div>
                    <p className="gd-meter__model">{prediction.model_id}</p>
                </div>
            ) : (
                <div className="gd-unavailable">
                    <p className="gd-unavailable__title">{t.notAvailable}</p>
                    <p>{t.reasons[prediction.reason] ?? t.reasons.no_validated_model}</p>
                </div>
            )}
        </li>
    );
}

export default function PredictionResults({ t, predictions }) {
    return (
        <section className="gd-panel gd-suspects" aria-labelledby="gd-suspects-heading">
            <h2 id="gd-suspects-heading">{t.suspectsHeading}</h2>
            <ul className="gd-suspect-row">
                {VIRUSES.map((virus) => (
                    <SuspectCard key={virus.id} t={t} virus={virus} prediction={predictions[virus.id]} />
                ))}
            </ul>
            <details className="gd-note-card">
                <summary>{t.whyNoPercent}</summary>
                {t.whyNoPercentBody.map((paragraph) => <p key={paragraph}>{paragraph}</p>)}
            </details>
        </section>
    );
}
