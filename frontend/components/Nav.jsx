"use client";

import Link from "next/link";
import { useEffect, useId, useRef, useState } from "react";
import { usePathname } from "next/navigation";

import Icon from "./Icon.jsx";
import { siteData } from "../data/siteData.js";
import "../css/nav.css";

// Static export may serve pages as /map or /map.html; both count as the same page.
function isCurrent(pathname, path) {
    const clean = (pathname ?? "").replace(/\.html$/, "").replace(/\/$/, "");
    return clean === path;
}

// Main navigation. At 900 px and wider every link is visible; below that a Menu button
// (a disclosure: aria-expanded + aria-controls) shows the same list. CSS decides which layout
// applies, so the open state only matters on narrow screens.
export default function Nav() {
    const pathname = usePathname();
    const [open, setOpen] = useState(false);
    const listId = useId();
    const navRef = useRef(null);
    const toggleRef = useRef(null);

    // A new page closes the menu.
    useEffect(() => { setOpen(false); }, [pathname]);

    // While open: Escape closes and returns focus to the button; a press outside closes.
    useEffect(() => {
        if (!open) return undefined;
        const onKey = (event) => {
            if (event.key !== "Escape") return;
            setOpen(false);
            toggleRef.current?.focus();
        };
        const onPointer = (event) => {
            if (!navRef.current?.contains(event.target)) setOpen(false);
        };
        document.addEventListener("keydown", onKey);
        document.addEventListener("pointerdown", onPointer);
        return () => {
            document.removeEventListener("keydown", onKey);
            document.removeEventListener("pointerdown", onPointer);
        };
    }, [open]);

    return (
        <nav ref={navRef} className="site-nav" aria-label="Main">
            <button ref={toggleRef} type="button" className="site-nav__toggle" aria-expanded={open}
                aria-controls={listId} onClick={() => setOpen((value) => !value)}>
                <Icon name={open ? "close" : "menu"} />
                Menu
            </button>
            <ul id={listId} className="site-nav__list" data-open={open}>
                {siteData.navigation.map((item) => {
                    const current = isCurrent(pathname, item.path);
                    return (
                        <li key={item.id}>
                            <Link href={item.path} className={`site-nav__link site-nav__link--${item.id}`}
                                aria-current={current ? "page" : undefined} onClick={() => setOpen(false)}>
                                <Icon name={item.icon} />
                                {item.label}
                            </Link>
                        </li>
                    );
                })}
            </ul>
        </nav>
    );
}
