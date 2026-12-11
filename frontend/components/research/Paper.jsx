"use client";
// Research Lab "paper" layout (Visual Pilot Stage 4): every tab reads as Abstract, Methods, Data provenance,
// Results, Definitions, Reproducibility and Limitations.
// Input : the tab id, the catalog (for counts already shown by the tab), the tab's API state and the results.
// Output: presentation only. Definitions, limitations and provenance are rendered verbatim from the API
//         metadata; while it is loading or failed, those sections say so instead of inventing content.
import { paperSections, researchCopy as t, tabCopy } from "./copy.js";

function MetadataSection({ metadata, children }) {
    return metadata ? children(metadata) : <p className="rl-note">{t.metadataPending}</p>;
}

function Provenance({ metadata }) {
    const labels = t.provenanceLabels;
    return <dl className="rl-dl">
        <dt>{labels.phase}</dt><dd>{metadata.phase}</dd>
        <dt>{labels.version}</dt><dd>{metadata.version}</dd>
        <dt>{labels.availability}</dt><dd>{metadata.availability}</dd>
        {metadata.provenance.map(p => [
            <dt key={p.artifact + "-a"}>{labels.artifact}</dt>, <dd key={p.artifact + "-b"} className="rl-mono">{p.artifact}</dd>,
            <dt key={p.artifact + "-c"}>{labels.sha256}</dt>, <dd key={p.artifact + "-d"} className="rl-mono rl-hash">{p.sha256}</dd>
        ])}
    </dl>;
}

export default function ResearchPaper({ tab, catalog, state, children }) {
    const copy = tabCopy[tab];
    const metadata = state.result?.metadata;
    const id = name => `rl-${tab}-${name}`;
    const labels = t.reproducibilityLabels;
    const body = {
        abstract: copy.abstract(catalog).map(text => <p key={text} className="rl-prose">{text}</p>),
        methods: copy.methods(catalog).map(text => <p key={text} className="rl-prose">{text}</p>),
        provenance: <MetadataSection metadata={metadata}>{m => <Provenance metadata={m} />}</MetadataSection>,
        results: children,
        definitions: <MetadataSection metadata={metadata}>{m => <ul className="rl-list">{m.definitions.map(text => <li key={text}>{text}</li>)}</ul>}</MetadataSection>,
        reproducibility: <dl className="rl-dl">
            <dt>{labels.check}</dt><dd><code className="rl-code">{copy.check}</code><span className="rl-note">{t.checkNote}</span></dd>
            <dt>{labels.where}</dt><dd><code className="rl-code">backend/</code></dd>
            <dt>{labels.request}</dt><dd className="rl-mono">{state.result?.request_id ?? state.error?.requestId ?? (state.loading ? t.metadataPending : "N/A")}</dd>
        </dl>,
        limitations: <MetadataSection metadata={metadata}>{m => <ul className="rl-list">{m.limitations.map(text => <li key={text}>{text}</li>)}</ul>}</MetadataSection>
    };
    return <article className="rl-paper">
        <details className="rl-contents">
            <summary>{t.contents}</summary>
            <ol>{paperSections.map(([key, label]) => <li key={key}><a href={"#" + id(key)}>{label}</a></li>)}</ol>
        </details>
        {paperSections.map(([key, label], i) => <section key={key} className={`rl-paper__section rl-paper__section--${key}`} aria-labelledby={id(key)}>
            <h2 id={id(key)}><span className="rl-paper__number" aria-hidden="true">{i + 1}</span>{label}</h2>
            {body[key]}
        </section>)}
    </article>;
}
