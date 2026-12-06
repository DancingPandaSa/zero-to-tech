import GermDetective from "../../components/GermDetective.jsx";
import { detectiveData } from "../../data/pageData.js";

// Germ Detective's own header is the hero here, so the page title is only for screen readers.
export default function DetectivePage() {
    return (
        <div className="page">
            <h1 className="visually-hidden">{detectiveData.title}</h1>
            <GermDetective />
        </div>
    );
}
