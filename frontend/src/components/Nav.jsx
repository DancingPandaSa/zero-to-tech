
import { NavLink } from "react-router-dom";
import { siteData } from "../data/siteData.js";
import "../css/nav.css";

export default function Nav() {
    return (
        <nav className="tabs" aria-label="Dashboard pages">

            {siteData.navigation.map((item) => (

                <NavLink
                    key={item.id}
                    to={item.path}
                    className={({ isActive }) =>
                        `tab-button ${isActive ? "active" : ""}`
                    }
                >
                    {item.label}
                </NavLink>

            ))}

        </nav>
    );
}
