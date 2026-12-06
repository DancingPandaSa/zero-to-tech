import Link from "next/link";
import Nav from "./Nav.jsx";
import { Flasky } from "./Mascots.jsx";
import { siteData } from "../data/siteData.js";
import "../css/header.css";

export default function Header() {
    return (
        <header className="site-header">
            <Link href="/" className="site-brand" aria-label={`${siteData.title} home`}>
                <Flasky size={56} className="site-brand__logo" />
                <span>
                    <span className="site-brand__title">{siteData.title}</span>
                    <span className="site-brand__tagline">{siteData.tagline}</span>
                </span>
            </Link>
            <Nav />
        </header>
    );
}
