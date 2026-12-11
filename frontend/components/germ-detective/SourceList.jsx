// Links to the pages a statement comes from, with the date shown on each page.
// `topic` is added to the summary for screen readers only, so the many "Sources" disclosures can be told apart.
export default function SourceList({ t, sources, wording, topic }) {
    if (!sources?.length) return null;
    return (
        <details className="gd-sources">
            <summary>{t.sources}{topic && <span className="gd-visually-hidden">: {topic}</span>}</summary>
            <ul>
                {sources.map((source) => (
                    <li key={source.url}>
                        <a href={source.url} target="_blank" rel="noopener noreferrer">{source.org} — {source.title}</a>
                        {source.shown_date && <span className="gd-sources__date"> ({source.shown_date})</span>}
                    </li>
                ))}
            </ul>
            {wording?.length > 0 && (
                <>
                    <p className="gd-sources__label">{t.sourceQuote}:</p>
                    {wording.map((quote) => <blockquote key={quote} lang="en">{quote}</blockquote>)}
                </>
            )}
        </details>
    );
}
