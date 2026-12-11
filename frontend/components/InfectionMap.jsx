import StatePanel from "./StatePanel.jsx";
import "../css/map.css";

// The map itself is not built yet; this keeps the page and its frame ready for it.
export default function InfectionMap() {
    return (
        <section className="cartoon-card map-card" aria-labelledby="map-heading">
            <div className="section-heading">
                <h2 id="map-heading">Ward map</h2>
                <span className="cartoon-badge">🧪 Synthetic data</span>
            </div>
            <div className="map-container">
                <StatePanel kind="empty" title="Map content goes here.">
                    The ward map is still being built in the lab.
                </StatePanel>
            </div>
        </section>
    );
}
