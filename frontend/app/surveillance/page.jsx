import PageHeader from "../../components/PageHeader.jsx";
import SurveillanceDashboard from "../../components/surveillance/SurveillanceDashboard.jsx";
import { surveillanceData } from "../../data/pageData.js";

export const metadata = { title: "Symptom Surveillance | Germ Lab" };

// Visual Pilot Stage 2: Symptom Watch in the Scientific Minimalism style (opted in by gl-scope).
export default function SurveillancePage() {
    return <div className="page gl-scope">
        <PageHeader eyebrow={surveillanceData.eyebrow} title={surveillanceData.title} dek={surveillanceData.dek} meta={surveillanceData.meta} />
        <SurveillanceDashboard />
    </div>;
}
