import WardMap from "./WardMap.jsx";
import { mapData } from "../data/pageData.js";
import { WARD_STATUSES, wardMapExample } from "../data/wardMapExample.js";
import "../css/map.css";

// Infection Map: a hypothetical, clearly labelled example of three areas (emergency, outpatient, inpatient).
// Data comes from data/wardMapExample.js only; nothing is fetched and no real patient is shown.
export default function InfectionMap() {
    return (
        <section className="infection-map gl-panel" aria-labelledby="map-heading">
            <h2 id="map-heading">{mapData.sectionTitle}</h2>
            <p className="infection-map__notice"><strong>{mapData.noticeHeading}</strong> {mapData.notice}</p>
            <div className="infection-map__legend">
                <p className="infection-map__legend-title" id="map-legend">{mapData.legendTitle}</p>
                <ul aria-labelledby="map-legend">
                    {WARD_STATUSES.map((s) => (
                        <li key={s.id}><span className={`ward-bed ward-bed--${s.id}`} aria-hidden="true">{s.mark}</span>{s.label}</li>
                    ))}
                </ul>
            </div>
            <div className="infection-map__wards">
                {wardMapExample.map((ward) => <WardMap key={ward.id} ward={ward} statuses={WARD_STATUSES} />)}
            </div>
        </section>
    );
}
