
import Nav from "./Nav.jsx";
import "../css/header.css";

export default function Header({ page, setPage }) {
    return (
        <header className="header">

            <h1>Hospital Infection Dashboard</h1>

            <Nav page={page} setPage={setPage} />

        </header>
    );
}
