import PageHeader from "../../components/PageHeader.jsx";
import ResearchLab from "../../components/research/ResearchLab.jsx";
import { researchData } from "../../data/pageData.js";
export const metadata={title:"The Research Lab | Germ Lab"};

// Visual Pilot Stage 4: Research Lab in the Scientific Minimalism style (opted in by gl-scope).
export default function ResearchPage() {
    return <div className="page gl-scope"><PageHeader eyebrow={researchData.eyebrow} title={researchData.title} dek={researchData.dek} meta={researchData.meta} /><ResearchLab /></div>;
}
