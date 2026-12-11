import PageHeader from "../../components/PageHeader.jsx";
import GermDetective from "../../components/GermDetective.jsx";
import { detectiveData } from "../../data/pageData.js";

// Visual Pilot Stage 3: Germ Detective in the Scientific Minimalism style (opted in by gl-scope).
export default function DetectivePage() {
    return (
        <div className="page gl-scope">
            <PageHeader eyebrow={detectiveData.eyebrow} title={detectiveData.title} dek={detectiveData.dek} meta={detectiveData.meta} />
            <GermDetective />
        </div>
    );
}
