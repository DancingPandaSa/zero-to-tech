"use client";

import AnimatedNumber from "../AnimatedNumber.jsx";
import { VIRUSES } from "./copy.js";
import { VirusMascot } from "./mascots.jsx";

// A value is drawn only when the backend returns one from an approved model.
// null never becomes an empty bar, because an empty bar reads as "0%".
function SuspectCard({ t, locale, virus, prediction }) {
    const name = locale === "zh-TW" ? virus.zh : virus.en;
    const hasValue = prediction.status === "ok" && typeof prediction.value === "number";
    return (
        <li className={`gd-suspect gd-suspect--${virus.mascot}`} data-pop>
            <div className="gd-suspect__mascot">
                <VirusMascot mascot={virus.mascot} size={84} />
                {!hasValue && <span className="gd-suspect__mask" aria-hidden="true">?</span>}
            </div>
            <h4>{name} <span className="gd-suspect__nick">“{virus.nickname}”</span></h4>
            {hasValue ? (
                <div className="gd-meter">
                    <p className="gd-meter__label">{t.modelEstimate}</p>
                    <p className="gd-meter__value"><AnimatedNumber value={prediction.value * 100} suffix="%" /></p>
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

export default function PredictionResults({ t, locale, predictions }) {
    return (
        <section className="gd-panel gd-suspects" aria-labelledby="gd-suspects-heading">
            <h3 id="gd-suspects-heading">④ {t.suspectsHeading}</h3>
            <ul className="gd-suspect-row">
                {VIRUSES.map((virus) => (
                    <SuspectCard key={virus.id} t={t} locale={locale} virus={virus} prediction={predictions[virus.id]} />
                ))}
            </ul>
            <details className="gd-note-card">
                <summary>✏️ {t.whyNoPercent}</summary>
                {t.whyNoPercentBody.map((paragraph) => <p key={paragraph}>{paragraph}</p>)}
            </details>
        </section>
    );
}
