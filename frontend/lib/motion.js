"use client";

import { useEffect, useState } from "react";
import { animate, stagger } from "animejs";

const QUERY = "(prefers-reduced-motion: reduce)";

export function prefersReducedMotion() {
    return typeof window !== "undefined" && window.matchMedia(QUERY).matches;
}

// Re-renders when the user changes the system setting.
export function usePrefersReducedMotion() {
    const [reduced, setReduced] = useState(false);
    useEffect(() => {
        const media = window.matchMedia(QUERY);
        const update = () => setReduced(media.matches);
        update();
        media.addEventListener("change", update);
        return () => media.removeEventListener("change", update);
    }, []);
    return reduced;
}

// Springy entrance for every [data-pop] element inside the container.
export function popIn(container) {
    if (!container || prefersReducedMotion()) return null;
    const targets = container.querySelectorAll("[data-pop]");
    if (!targets.length) return null;
    return animate(targets, {
        opacity: { from: 0 },
        translateY: { from: 18 },
        scale: { from: 0.92 },
        delay: stagger(60),
        duration: 520,
        ease: "outBack"
    });
}

// A card's back face flips into view (rotates from edge-on to flat).
export function flipIn(element) {
    if (!element || prefersReducedMotion()) return null;
    return animate(element, {
        rotateX: { from: -80 },
        opacity: { from: 0 },
        duration: 420,
        ease: "outBack"
    });
}

// Squash and stretch for a pressed button.
export function squash(element) {
    if (!element || prefersReducedMotion()) return null;
    return animate(element, {
        scaleX: [{ to: 1.12 }, { to: 0.96 }, { to: 1 }],
        scaleY: [{ to: 0.82 }, { to: 1.06 }, { to: 1 }],
        duration: 420,
        ease: "outQuad"
    });
}
