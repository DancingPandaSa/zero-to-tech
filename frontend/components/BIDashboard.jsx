import ResultCard from "./ResultCard.jsx";
import { infectionData } from "../data/infectionData.js";
import "../css/bi.css";

export default function BIDashboard() {

    const totalCount = infectionData.reduce(
        (total, item) => total + item.count,
        0
    );

    return (
        <article className="card">

            <h2>BI Dashboard</h2>

            <div className="statistics">

                {infectionData.map((item) => (

                    <ResultCard
                        key={item.id}
                        title={item.title}
                        count={item.count}
                    />

                ))}

                <ResultCard
                    title="Total Cases"
                    count={totalCount}
                />

            </div>

        </article>
    );
}