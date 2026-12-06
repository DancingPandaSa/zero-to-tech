"use client";

import { useEffect, useRef, useState } from "react";
import { flipIn } from "../../lib/motion.js";
import SourceList from "./SourceList.jsx";
import { PREVENTION_ICONS, TEST_ICONS } from "./copy.js";

function Status({ t, state }) {
    if (state.error) return <p className="gd-note" role="status">{t.knowledgeError} ({state.error.code})</p>;
    if (!state.data) return <p className="gd-note" role="status">{t.loadingKnowledge}</p>;
    return null;
}

// Each test card flips open (a disclosure button, so it works with keyboard and screen readers).
function TestCard({ t, test }) {
    const [open, setOpen] = useState(false);
    const panelRef = useRef(null);
    const panelId = `gd-test-${test.id}`;
    useEffect(() => {
        if (!open) return undefined;
        const animation = flipIn(panelRef.current);
        return () => animation?.revert();
    }, [open]);
    return (
        <li className={`gd-test-card ${open ? "is-open" : ""}`}>
            <button type="button" className="gd-test-card__front" aria-expanded={open} aria-controls={panelId}
                onClick={() => setOpen(!open)}>
                <span className="gd-test-card__icon" aria-hidden="true">{TEST_ICONS[test.icon] ?? "🧫"}</span>
                <span className="gd-test-card__title">{test.title}</span>
                <span className="gd-test-card__purpose">{test.purpose}</span>
            </button>
            <div id={panelId} ref={panelRef} className="gd-test-card__back" hidden={!open}>
                <dl>
                    <dt>{t.timing}</dt><dd>{test.timing}</dd>
                    <dt>{t.limitations}</dt><dd>{test.limitations}</dd>
                </dl>
                <SourceList t={t} sources={test.sources} wording={test.source_wording} />
            </div>
        </li>
    );
}

export function TestExplorer({ t, state }) {
    return (
        <section className="gd-panel gd-tests" aria-labelledby="gd-tests-heading">
            <h3 id="gd-tests-heading">⑤ {t.testsHeading}</h3>
            <p className="gd-hint">{t.testsIntro}</p>
            <Status t={t} state={state} />
            {state.data && (
                <ul className="gd-test-grid">
                    {state.data.items.map((test) => <TestCard key={test.id} t={t} test={test} />)}
                </ul>
            )}
        </section>
    );
}

export function PreventionTips({ t, state }) {
    return (
        <section className="gd-panel gd-tips" aria-labelledby="gd-tips-heading">
            <h3 id="gd-tips-heading">⑥ {t.preventionHeading}</h3>
            <Status t={t} state={state} />
            {state.data && (
                <ul className="gd-tip-grid">
                    {state.data.items.map((tip) => (
                        <li key={tip.id} className="gd-tip">
                            <span className="gd-tip__icon" aria-hidden="true">{PREVENTION_ICONS[tip.icon] ?? "✨"}</span>
                            <h4>{tip.title}</h4>
                            <p>{tip.text}</p>
                            <SourceList t={t} sources={tip.sources} wording={tip.source_wording} />
                        </li>
                    ))}
                </ul>
            )}
        </section>
    );
}
