import PageHeading from "../../components/PageHeading.jsx";
import BIDashboard from "../../components/BIDashboard.jsx";
import { Covy, Fluffy } from "../../components/Mascots.jsx";
import { dashboardData } from "../../data/pageData.js";

export default function VirusTrackerPage() {
    return (
        <div className="page">
            <PageHeading eyebrow={dashboardData.eyebrow} title={dashboardData.title} subtitle={dashboardData.subtitle}
                tone="matcha" mascots={<><Covy size={96} /><Fluffy size={96} /></>} />
            <BIDashboard />
        </div>
    );
}
