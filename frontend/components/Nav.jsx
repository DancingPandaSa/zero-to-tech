"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import { siteData } from "../data/siteData.js";
import "../css/nav.css";

// Static export may serve pages as /map or /map.html; both count as the same page.
function isCurrent(pathname, path) {
    const clean = (pathname ?? "").replace(/\.html$/, "").replace(/\/$/, "");
    return clean === path;
}

export default function Nav() {
    const pathname = usePathname();
    return (
        <nav className="site-nav" aria-label="Main">
            {siteData.navigation.map((item) => {
                const current = isCurrent(pathname, item.path);
                return (
                    <Link key={item.id} href={item.path} className={`site-nav__link site-nav__link--${item.id}`}
                        aria-current={current ? "page" : undefined}>
                        <span aria-hidden="true">{item.icon}</span> {item.label}
                    </Link>
                );
            })}
        </nav>
    );
}
