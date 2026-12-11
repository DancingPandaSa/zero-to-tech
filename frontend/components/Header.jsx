import Link from "next/link";
import Nav from "./Nav.jsx";
import { siteData } from "../data/siteData.js";
import "../css/header.css";

// Site header: text brand and the main navigation. Shared by every page.
export default function Header() {
    return (
        <header className="site-header">
            <div className="site-header__inner">
                <Link href="/" className="site-brand" aria-label={`${siteData.title} home`}>{siteData.title}</Link>
                <Nav />
            </div>
        </header>
    );
}
