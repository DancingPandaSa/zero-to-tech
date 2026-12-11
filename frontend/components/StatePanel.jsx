import { Detective } from "./Mascots.jsx";
import Icon from "./Icon.jsx";
import "../css/state-panel.css";

const MOOD = { loading: "search", empty: "think", error: "oops" };
const ROLE = { loading: "status", empty: "status", error: "alert" };
const ICON = { loading: "loading", empty: "info", error: "alert" };

// Loading, empty and error states. The role (status or alert) is the same in both appearances.
// "cartoon" (the default, used by pages not yet migrated) shows the detective; "scientific"
// (Visual Pilot pages) shows a line icon and a flat panel. The icon is decorative: the title says
// what happened, so the state never depends on the picture or its colour.
export default function StatePanel({ kind = "empty", title, children, appearance = "cartoon" }) {
    const scientific = appearance === "scientific";
    return (
        <div className={`state-panel state-panel--${kind}${scientific ? " state-panel--scientific" : ""}`} role={ROLE[kind]}>
            {scientific ? <Icon name={ICON[kind]} className="gl-icon state-panel__icon" /> : <Detective mood={MOOD[kind]} size={72} />}
            <div>
                <p className="state-panel__title">{title}</p>
                {children && <div className="state-panel__text">{children}</div>}
            </div>
        </div>
    );
}
