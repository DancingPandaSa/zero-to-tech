import SourceList from "./SourceList.jsx";

// Emergency warning: static (no animation), announced immediately, and placed first.
export default function TriageBanner({ t, triage }) {
    if (triage.level !== "emergency") return null;
    return (
        <section className="gd-triage" role="alert" aria-labelledby="gd-triage-heading">
            <h3 id="gd-triage-heading"><span aria-hidden="true">⚠️ </span>{t.triageHeading}</h3>
            <p className="gd-triage__message">{triage.message}</p>
            <p>{t.triageSigns}</p>
            <ul>{triage.matched_signs.map((sign) => <li key={sign.id}>{sign.label}</li>)}</ul>
            <SourceList t={t} sources={triage.sources}
                wording={triage.matched_signs.flatMap((sign) => sign.source_wording)} />
        </section>
    );
}

// The general "when to get help" advice, shown with every result.
export function GeneralAdvice({ t, triage }) {
    return (
        <aside className="gd-advice">
            <h4>{t.whenToGetHelp}</h4>
            <p>{triage.general_advice}</p>
            <SourceList t={t} sources={triage.sources} />
        </aside>
    );
}
