"use client";
import { useEffect, useRef } from "react";
import { animate } from "animejs";

export default function ResultCard({ title, count }) {

    const cardRef = useRef(null);
    const scoreRef = useRef(null);

    // Card entrance animation
    useEffect(() => {

        const animation = animate(cardRef.current, {
            opacity: [0, 1],
            translateY: [24, 0],
            duration: 700,
            ease: "outBack",
        });

        return () => animation.revert();

    }, []);

    // Number counting animation
    useEffect(() => {

        const score = { value: 0 };
        const element = scoreRef.current;

        element.textContent = "0";

        const animation = animate(score, {
            value: count,
            duration: 1500,
            ease: "outQuad",

            onUpdate: () => {
                element.textContent = Math.round(score.value);
            },
        });

        return () => animation.cancel();

    }, [count]);

    // Card layout
    return (
        <div className="stat-card" ref={cardRef}>

            <h3>{title}</h3>

            <p className="number" ref={scoreRef}>
                {count}
            </p>

            <p>Cases</p>

        </div>
    );
}
