import PageHeader from "../../components/PageHeader.jsx";
import InfectionMap from "../../components/InfectionMap.jsx";
import { mapData } from "../../data/pageData.js";

// Visual Pilot Stage 5: the Infection Map page in the Scientific Minimalism style (opted in by gl-scope).
// The map shows a hypothetical, clearly labelled example (data/wardMapExample.js); no real patients.
export default function MapPage() {
    return (
        <div className="page gl-scope">
            <PageHeader title={mapData.title} dek={mapData.dek} meta={mapData.meta} />
            <InfectionMap />
        </div>
    );
}
