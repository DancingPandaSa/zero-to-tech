import PageHeading from "../../components/PageHeading.jsx";
import InfectionMap from "../../components/InfectionMap.jsx";
import { Covy } from "../../components/Mascots.jsx";
import { mapData } from "../../data/pageData.js";

export default function MapPage() {
    return (
        <div className="page">
            <PageHeading eyebrow={mapData.eyebrow} title={mapData.title} subtitle={mapData.subtitle}
                tone="sky" mascots={<Covy size={96} />} />
            <InfectionMap />
        </div>
    );
}
