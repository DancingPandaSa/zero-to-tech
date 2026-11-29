import ResultCard from "./ResultCard.jsx";
import "../css/bi.css";

export default function BIDashboard() {

    const covidCount = 100;
    const fluCount = 50;

    return (
        <article className="card">

            <h2>BI Dashboard</h2>

            <div className="statistics">

                <ResultCard title="COVID-19" count={covidCount} />

                <ResultCard title="Influenza" count={fluCount} />

                <ResultCard
                    title="Total Cases"
                    count={covidCount + fluCount}
                />

            </div>

        </article>
    );
}