import PageHeading from "../../components/PageHeading.jsx";
import { Detective, Flasky } from "../../components/Mascots.jsx";
import SurveillanceDashboard from "../../components/surveillance/SurveillanceDashboard.jsx";

export const metadata = { title: "Symptom Surveillance | Germ Lab" };

export default function SurveillancePage() {
    return <div className="page">
        <PageHeading eyebrow="Symptom Surveillance" title="Symptom Watch!" tone="lavender"
            subtitle="Follow the symptoms. Explore the evidence. A synthetic surveillance lab notebook."
            mascots={<><Detective mood="search" size={96} /><Flasky size={80} /></>} />
        <SurveillanceDashboard />
    </div>;
}
