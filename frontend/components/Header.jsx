
import Nav from "./Nav.jsx";
import { siteData } from "../data/siteData.js";
import "../css/header.css";

export default function Header() {
    return (
        <header className="header">

            <h1>{siteData.title}</h1>

            <Nav />

        </header>
    );
}
