import { wardCounts } from "../lib/wardMap.js";

// One ward of the hypothetical Infection Map example: counts, a schematic floor plan (rooms with their beds)
// and the same beds as a table. Each bed shows a letter as well as a colour, and its full status is read out
// as text, so identity never rests on colour alone.
export default function WardMap({ ward, statuses }) {
    const counts = wardCounts(ward, statuses);
    const byId = Object.fromEntries(statuses.map((s) => [s.id, s]));
    const headingId = `ward-${ward.id}`;
    const positive = statuses.filter((s) => !["negative", "empty"].includes(s.id));
    return (
        <section className="ward" aria-labelledby={headingId}>
            <div className="ward__head">
                <h3 id={headingId}>{ward.name}</h3>
                <p className="ward__description">{ward.description}</p>
            </div>
            <dl className="ward__counts">
                <div><dt>Occupied</dt><dd>{counts.occupied} of {counts.total}</dd></div>
                {positive.map((s) => (
                    <div key={s.id}><dt>{s.label}</dt><dd>{counts.byStatus[s.id]}</dd></div>
                ))}
            </dl>
            <div className="ward__plan">
                {ward.rooms.map((room) => (
                    <div key={room.id} className="ward-room">
                        <p className="ward-room__name">{room.name}</p>
                        <ul className="ward-room__beds">
                            {room.beds.map((bed) => (
                                <li key={bed.id} className={`ward-bed ward-bed--${bed.status}`}>
                                    <span aria-hidden="true">{byId[bed.status].mark}</span>
                                    <span className="ward-visually-hidden">{bed.name}: {byId[bed.status].label}</span>
                                </li>
                            ))}
                        </ul>
                    </div>
                ))}
            </div>
            <details className="ward__table">
                <summary>{ward.name}: every bed as a table</summary>
                <div className="ward__table-scroll" tabIndex={0} role="region" aria-label={`${ward.name} beds`}>
                    <table>
                        <caption className="ward-visually-hidden">{ward.name}: status of every bed</caption>
                        <thead><tr><th scope="col">Area</th><th scope="col">Bed</th><th scope="col">Status</th></tr></thead>
                        <tbody>
                            {ward.rooms.flatMap((room) => room.beds.map((bed) => (
                                <tr key={bed.id}><td>{room.name}</td><td>{bed.name}</td><td>{byId[bed.status].label}</td></tr>
                            )))}
                        </tbody>
                    </table>
                </div>
            </details>
        </section>
    );
}
