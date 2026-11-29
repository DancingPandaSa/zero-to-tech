
import "../css/nav.css";
export default function Nav({ page, setPage }) {
    return (
        <nav className="tabs" aria-label="Dashboard pages">

            <button
                className={`tab-button ${page === "bi" ? "active" : ""}`}
                aria-pressed={page === "bi"}
                onClick={() => setPage("bi")}
            >
                BI &amp; AI
            </button>

            <button
                className={`tab-button ${page === "map" ? "active" : ""}`}
                aria-pressed={page === "map"}
                onClick={() => setPage("map")}
            >
                MAP
            </button>

        </nav>
    );
}
