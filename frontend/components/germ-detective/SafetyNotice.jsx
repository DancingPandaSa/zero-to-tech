// Always-visible safety notice (docs/germ-detective/medical-safety.md §2).
// Never collapsed or hidden in a tooltip. Before the first analysis it shows the four
// statements from copy.js; afterwards the backend's full list, which starts with the same four.
import Icon from "../Icon.jsx";

export default function SafetyNotice({ t, items }) {
    return (
        <aside className="gd-safety" aria-labelledby="gd-safety-heading">
            <h2 id="gd-safety-heading"><Icon name="info" className="gl-icon gd-heading-icon" />{t.safetyHeading}</h2>
            <ul>{items.map((item) => <li key={item}>{item}</li>)}</ul>
        </aside>
    );
}
