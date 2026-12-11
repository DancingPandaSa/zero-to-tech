"use client";

import { useState } from "react";

// A chart readout should speak when the user explores the chart, not every time data reloads
// (applying filters would otherwise announce every readout on the page).
// Output: the aria-live value for the readout, and handlers for the section that contains the chart.
export function useInteractionLive() {
    const [focusInside, setFocusInside] = useState(false);
    const [pointerInside, setPointerInside] = useState(false);
    const handlers = {
        onFocus: () => setFocusInside(true),
        onBlur: (event) => { if (!event.currentTarget.contains(event.relatedTarget)) setFocusInside(false); },
        onPointerEnter: () => setPointerInside(true),
        onPointerLeave: () => setPointerInside(false),
    };
    return [focusInside || pointerInside ? "polite" : "off", handlers];
}
