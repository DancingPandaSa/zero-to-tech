import PageHeader from "../../components/PageHeader.jsx";
import BIDashboard from "../../components/BIDashboard.jsx";
import { dashboardData } from "../../data/pageData.js";

// Visual Pilot Stage 1: the first page in the Scientific Minimalism style. The gl-scope class
// opts this page (and only this page) into css/scientific.css.
export default function VirusTrackerPage() {
    return (
        <div className="page gl-scope">
            <PageHeader eyebrow={dashboardData.eyebrow} title={dashboardData.title} dek={dashboardData.dek} meta={dashboardData.meta} />
            <BIDashboard />
        </div>
    );
}
