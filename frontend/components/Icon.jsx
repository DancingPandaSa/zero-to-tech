import { createElement } from "react";
import { ICONS } from "./icons.js";

// Decorative line icon. Always aria-hidden: the visible text next to it carries the meaning.
export default function Icon({ name, className = "gl-icon" }) {
    const parts = ICONS[name];
    if (!parts) return null;
    return (
        <svg className={className} viewBox="0 0 24 24" aria-hidden="true" focusable="false">
            {parts.map(([tag, attributes], index) => createElement(tag, { key: index, ...attributes }))}
        </svg>
    );
}
