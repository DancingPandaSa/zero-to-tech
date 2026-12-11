import Link from "next/link";
import PageHeading from "../components/PageHeading.jsx";
import { Covy, Detective, Flasky, Fluffy } from "../components/Mascots.jsx";
import { homeData } from "../data/pageData.js";
import "../css/home.css";

const ROOM_MASCOTS = {
    "/dashboard": <><Covy size={64} /><Fluffy size={64} /></>,
    "/detective": <Detective size={72} mood="search" />,
    "/map": <Covy size={64} />
};

// The lab's front door: one card per experiment.
export default function HomePage() {
    return (
        <div className="page">
            <PageHeading eyebrow={homeData.eyebrow} title={homeData.title} subtitle={homeData.subtitle}
                mascots={<><Flasky size={110} /><Fluffy variant="B" size={80} /></>} />
            <ul className="lab-rooms">
                {homeData.rooms.map((room) => (
                    <li key={room.path}>
                        <Link href={room.path} className={`lab-room lab-room--${room.tone}`}>
                            <span className="lab-room__mascots" aria-hidden="true">{ROOM_MASCOTS[room.path]}</span>
                            <span className="lab-room__title">{room.title}</span>
                            <span className="lab-room__text">{room.text}</span>
                            <span className="lab-room__go" aria-hidden="true">Open →</span>
                        </Link>
                    </li>
                ))}
            </ul>
        </div>
    );
}
