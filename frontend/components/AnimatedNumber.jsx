"use client";

import { useEffect, useRef } from "react";
import { animate } from "animejs";

export default function AnimatedNumber({ value, decimals = 0, suffix = "" }) {
    const elementRef = useRef(null);
    const scoreRef = useRef({ value: 0 });
    const format = (number) => number.toLocaleString("en-US", {
        minimumFractionDigits: decimals,
        maximumFractionDigits: decimals
    }) + suffix;

    useEffect(() => {
        const element = elementRef.current;
        const score = scoreRef.current;
        const render = () => {
            element.textContent = score.value.toLocaleString("en-US", {
                minimumFractionDigits: decimals,
                maximumFractionDigits: decimals
            }) + suffix;
        };
        if (value === null) {
            score.value = 0;
            element.textContent = "—";
            return;
        }
        const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
        if (reducedMotion.matches) {
            score.value = value;
            render();
            return;
        }
        render();
        const animation = animate(score, {
            value,
            duration: 1200,
            ease: "outQuad",
            onUpdate: render,
            onComplete: () => { score.value = value; render(); }
        });
        return () => animation.cancel();
    }, [value, decimals, suffix]);

    const label = value === null ? "No testing data" : format(value);
    return <span aria-label={label} role="img"><span ref={elementRef} aria-hidden="true">{value === null ? "—" : format(value)}</span></span>;
}
