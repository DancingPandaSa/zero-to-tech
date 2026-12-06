"use client";

import { useEffect, useRef } from "react";
import { animate } from "animejs";
import { prefersReducedMotion } from "../../lib/motion.js";
import { Detective } from "../Mascots.jsx";

// The detective paces back and forth with the magnifying glass while the backend works.
export function DetectiveLoading({ t }) {
    const walkerRef = useRef(null);
    useEffect(() => {
        if (prefersReducedMotion()) return undefined;
        const animation = animate(walkerRef.current, {
            translateX: [{ to: 60 }, { to: -60 }, { to: 0 }],
            rotate: [{ to: 6 }, { to: -6 }, { to: 0 }],
            duration: 2400,
            ease: "inOutSine",
            loop: true
        });
        return () => animation.cancel();
    }, []);
    return (
        <div className="gd-panel gd-loading" role="status">
            <div ref={walkerRef} className="gd-loading__walker"><Detective mood="search" size={110} /></div>
            <p>{t.investigating}</p>
        </div>
    );
}

export function ErrorPanel({ t, error, onRetry }) {
    return (
        <div className="gd-panel gd-error" role="alert">
            <Detective mood="oops" size={96} />
            <div>
                <h3>{t.errorHeading}</h3>
                <p>{error.message}</p>
                <p className="gd-error__meta">
                    {t.errorCode}: <code>{error.code}</code>
                    {error.requestId && <> · {t.requestId}: <code>{error.requestId}</code></>}
                </p>
                <button type="button" className="gd-button gd-button--primary" onClick={onRetry}>{t.retry}</button>
            </div>
        </div>
    );
}
