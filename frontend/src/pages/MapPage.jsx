import PageHeading from "../components/PageHeading.jsx";
import InfectionMap from "../components/InfectionMap.jsx";

import { mapData } from "../data/pageData.js";

export default function MapPage() {
    return (
        <section
            id="map-page"
            className="tab-content active"
        >

            <PageHeading
                title={mapData.title}
                subtitle={mapData.subtitle}
            />

            <InfectionMap />

        </section>
    );
}