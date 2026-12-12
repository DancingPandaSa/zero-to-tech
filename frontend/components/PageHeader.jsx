// Editorial page header (Scientific Minimalism): eyebrow, the page's only h1, a one-sentence dek and
// a meta line naming the data basis. Every page uses it; the cartoon PageHeading was removed.
export default function PageHeader({ eyebrow, title, dek, meta }) {
    return (
        <header className="gl-page-header">
            {eyebrow && <p className="gl-page-header__eyebrow">{eyebrow}</p>}
            <h1>{title}</h1>
            {dek && <p className="gl-page-header__dek">{dek}</p>}
            {meta && <p className="gl-page-header__meta">{meta}</p>}
        </header>
    );
}
