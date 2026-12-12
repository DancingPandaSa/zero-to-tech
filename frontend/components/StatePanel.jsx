import Icon from "./Icon.jsx";
import "../css/state-panel.css";

const ROLE = { loading: "status", empty: "status", error: "alert" };
const ICON = { loading: "loading", empty: "info", error: "alert" };

// Loading, empty and error states: a flat panel with a line icon. The icon is decorative: the title
// says what happened, so the state never depends on the picture or its colour.
export default function StatePanel({ kind = "empty", title, children }) {
    return (
        <div className={`state-panel state-panel--${kind}`} role={ROLE[kind]}>
            <Icon name={ICON[kind]} className="gl-icon state-panel__icon" />
            <div>
                <p className="state-panel__title">{title}</p>
                {children && <div className="state-panel__text">{children}</div>}
            </div>
        </div>
    );
}
