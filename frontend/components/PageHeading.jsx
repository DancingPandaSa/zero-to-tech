import "../css/page-heading.css";

export default function PageHeading({ title, subtitle }) {
    return (
        <div className="page-heading">

            <h2>{title}</h2>

            <p>{subtitle}</p>

        </div>
    );
}