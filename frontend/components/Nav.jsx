
"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import { siteData } from "../data/siteData.js";
import "../css/nav.css";

export default function Nav() {

    const pathname = usePathname();

    return (
        <nav className="tabs">

            {siteData.navigation.map((item) => (

                <Link
                    key={item.id}
                    href={item.path}
                    className={`tab-button ${
                        pathname === item.path ? "active" : ""
                    }`}
                >
                    {item.label}
                </Link>

            ))}

        </nav>
    );
}
