import AnimatedNumber from "./AnimatedNumber.jsx";
import { Covy, Fluffy } from "./Mascots.jsx";

const groups = [
    { id: "covid", label: "COVID-19", pathogens: ["COVID19"], Mascot: Covy },
    { id: "flu", label: "Influenza", pathogens: ["FLU_A", "FLU_B"], Mascot: Fluffy }
];

export default function PathogenSummary({ daily }) {
    return <div className="pathogen-summaries">
        {groups.map((group) => {
            const days = daily.map((day) => ({
                date: day.date,
                tests: group.pathogens.reduce((sum, id) => sum + day.tests[id], 0),
                positives: group.pathogens.reduce((sum, id) => sum + day.positives[id], 0)
            }));
            const total = days.reduce((sum, day) => sum + day.tests, 0);
            const positives = days.reduce((sum, day) => sum + day.positives, 0);
            return <section key={group.id} className={`pathogen-summary pathogen-summary--${group.id}`}>
                <div className="pathogen-summary__head">
                    <h3>{group.label}</h3>
                    <span className="pathogen-summary__mascot" aria-hidden="true"><group.Mascot size={56} /></span>
                </div>
                <p className="pathogen-total"><AnimatedNumber value={total} /></p>
                <p>Total test result items</p>
                <div className="pathogen-period"><span>{days[0].date}</span><span>{days.at(-1).date}</span></div>
                <div className="pathogen-summary-footer">
                    <span><strong><AnimatedNumber value={positives} /></strong> positive results</span>
                    <span><strong><AnimatedNumber value={total ? positives / total * 100 : null} decimals={1} suffix="%" /></strong> positivity</span>
                </div>
                {!total && <p>No tests in this period.</p>}
            </section>;
        })}
    </div>;
}
