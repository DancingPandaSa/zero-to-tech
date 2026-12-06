import { Detective } from "./Mascots.jsx";
import "../css/state-panel.css";

const MOOD = { loading: "search", empty: "think", error: "oops" };
const ROLE = { loading: "status", empty: "status", error: "alert" };

// Loading, empty and error states, all in the same cartoon frame with the detective.
export default function StatePanel({ kind = "empty", title, children }) {
    return (
        <div className={`state-panel state-panel--${kind}`} role={ROLE[kind]}>
            <Detective mood={MOOD[kind]} size={72} />
            <div>
                <p className="state-panel__title">{title}</p>
                {children && <div className="state-panel__text">{children}</div>}
            </div>
        </div>
    );
}
