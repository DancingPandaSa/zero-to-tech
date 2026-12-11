"use client";

import { useState } from "react";
import SourceList from "./SourceList.jsx";

function Status({ t, state }) {
    if (state.error) return <p className="gd-note" role="status">{t.knowledgeError} ({state.error.code})</p>;
    if (!state.data) return <p className="gd-note" role="status">{t.loadingKnowledge}</p>;
    return null;
}

// Each test card opens like a disclosure (a button with aria-expanded, so it works with keyboard and screen readers).
function TestCard({ t, test }) {
    const [open, setOpen] = useState(false);
    const panelId = `gd-test-${test.id}`;
    return (
        <li className={`gd-test-card ${open ? "is-open" : ""}`}>
            <button type="button" className="gd-test-card__front" aria-expanded={open} aria-controls={panelId}
                onClick={() => setOpen(!open)}>
                <span className="gd-test-card__title">{test.title}</span>
                <span className="gd-test-card__purpose">{test.purpose}</span>
            </button>
            <div id={panelId} className="gd-test-card__back" hidden={!open}>
                <dl>
                    <dt>{t.timing}</dt><dd>{test.timing}</dd>
                    <dt>{t.limitations}</dt><dd>{test.limitations}</dd>
                </dl>
                <SourceList t={t} sources={test.sources} wording={test.source_wording} topic={test.title} />
            </div>
        </li>
    );
}

export function TestExplorer({ t, state }) {
    return (
        <section className="gd-panel gd-tests" aria-labelledby="gd-tests-heading">
            <h2 id="gd-tests-heading">{t.testsHeading}</h2>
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
            <h2 id="gd-tips-heading">{t.preventionHeading}</h2>
            <Status t={t} state={state} />
            {state.data && (
                <ul className="gd-tip-grid">
                    {state.data.items.map((tip) => (
                        <li key={tip.id} className="gd-tip">
                            <h3>{tip.title}</h3>
                            <p>{tip.text}</p>
                            <SourceList t={t} sources={tip.sources} wording={tip.source_wording} topic={tip.title} />
                        </li>
                    ))}
                </ul>
            )}
        </section>
    );
}
