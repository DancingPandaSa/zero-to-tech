import Link from "next/link";
import PageHeader from "../components/PageHeader.jsx";
import Icon from "../components/Icon.jsx";
import { homeData } from "../data/pageData.js";
import { siteData } from "../data/siteData.js";
import "../css/home.css";

// Visual Pilot Stage 5: the home page in the Scientific Minimalism style (opted in by gl-scope).
// Titles, paths and icons come from the navigation, so a page is named the same everywhere;
// homeData only adds the one-sentence description and an optional status.
const NAVIGATION = Object.fromEntries(siteData.navigation.map((item) => [item.id, item]));

export default function HomePage() {
    return (
        <div className="page gl-scope home-page">
            <PageHeader title={homeData.title} dek={homeData.dek} meta={homeData.meta} />
            <ul className="home-rooms">
                {homeData.rooms.map(({ id, text, status }) => {
                    const page = NAVIGATION[id];
                    return (
                        <li key={id}>
                            <Link href={page.path} className="home-room">
                                <span className="home-room__title">
                                    <Icon name={page.icon} className="gl-icon home-room__icon" />
                                    {page.label}
                                </span>
                                <span className="home-room__text">{text}</span>
                                {status && <span className="home-room__status">{status}</span>}
                            </Link>
                        </li>
                    );
                })}
            </ul>
        </div>
    );
}
