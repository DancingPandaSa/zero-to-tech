import PageHeading from "../../components/PageHeading.jsx";
import ResearchMascot from "../../components/research/ResearchMascot.jsx";
import ResearchLab from "../../components/research/ResearchLab.jsx";
export const metadata={title:"The Research Lab | Germ Lab"};
export default function ResearchPage() {
    return <div className="page"><PageHeading eyebrow="Synthetic surveillance research" title="The Research Lab" subtitle="Explore. Experiment. Understand." tone="sky" mascots={<ResearchMascot />} /><ResearchLab /></div>;
}
