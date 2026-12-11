import "../css/page-heading.css";

// Page hero: eyebrow, big title, one-line intro and an optional pair of mascots.
// `tone` picks the background fill from the design tokens (butter, matcha, lavender, sky).
export default function PageHeading({ eyebrow, title, subtitle, tone = "butter", mascots = null }) {
    return (
        <header className={`page-hero page-hero--${tone}`}>
            <div>
                {eyebrow && <p className="page-hero__eyebrow">{eyebrow}</p>}
                <h1>{title}</h1>
                <p>{subtitle}</p>
            </div>
            {mascots && <div className="page-hero__mascots" aria-hidden="true">{mascots}</div>}
        </header>
    );
}
