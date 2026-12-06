// Original flask researcher, using the existing cartoon shapes and design tokens.
export default function ResearchMascot() {
    return <svg viewBox="0 0 140 140" width="120" height="120" aria-hidden="true" focusable="false">
        <g stroke="var(--color-ink)" strokeWidth="4" strokeLinecap="round" strokeLinejoin="round">
            <path d="M51 19h38M56 20v35L32 99q-8 22 15 23h46q23-1 15-23L84 55V20" fill="var(--color-surface)" />
            <path d="M44 87h52l11 21q2 9-13 10H46q-15-1-12-10Z" fill="var(--color-sky)" />
            <path d="M36 96Q14 88 19 73M104 96q22-8 17-23M53 122l-9 10M87 122l9 10" fill="none" />
            <circle cx="18" cy="69" r="7" fill="var(--color-surface)" /><circle cx="121" cy="69" r="7" fill="var(--color-surface)" />
            <circle cx="57" cy="85" r="13" fill="var(--color-paper)" /><circle cx="84" cy="85" r="13" fill="var(--color-paper)" /><path d="M70 84h2M59 104q11 10 22 0" fill="none" />
            <ellipse cx="58" cy="85" rx="3" ry="5" fill="var(--color-ink)" /><ellipse cx="83" cy="85" rx="3" ry="5" fill="var(--color-ink)" />
            <circle cx="68" cy="43" r="5" fill="var(--color-butter)" /><circle cx="76" cy="9" r="4" fill="var(--color-matcha)" />
        </g>
    </svg>;
}
