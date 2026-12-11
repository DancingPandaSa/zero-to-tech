// Original GERM LAB! characters drawn from simple shapes, shared by every page. Decorative only: every
// mascot is aria-hidden, and anything it "says" is also written as text nearby.

const INK = "#292722";
const CREAM = "#FFFDF7";

function svgProps(className, size) {
    return {
        className: `gd-mascot ${className ?? ""}`,
        width: size,
        height: size,
        viewBox: "0 0 120 120",
        "aria-hidden": true,
        focusable: "false"
    };
}

// Pie-cut eye: a black oval with a small wedge of light, the 1930s cartoon look.
function PieEye({ x, y, closed = false }) {
    if (closed) return <path d={`M${x - 5} ${y} q5 4 10 0`} stroke={INK} strokeWidth="3" fill="none" strokeLinecap="round" />;
    return (
        <g>
            <ellipse cx={x} cy={y} rx="4.5" ry="6.5" fill={INK} />
            <path d={`M${x} ${y - 1} L${x + 3.5} ${y - 5} A6 6 0 0 1 ${x + 4.4} ${y - 1.5} Z`} fill={CREAM} />
        </g>
    );
}

function Glove({ x, y }) {
    return (
        <g>
            <circle cx={x} cy={y} r="7" fill={CREAM} stroke={INK} strokeWidth="3" />
            <path d={`M${x - 3} ${y - 2} v4 M${x} ${y - 3} v5 M${x + 3} ${y - 2} v4`} stroke={INK} strokeWidth="1.5" />
        </g>
    );
}

const DETECTIVE_ARMS = {
    idle: { left: "M42 88 C30 92 22 84 20 74", right: "M78 88 C92 84 100 74 102 62", leftHand: [20, 72], rightHand: [102, 60] },
    search: { left: "M42 88 C28 94 18 92 14 84", right: "M78 88 C90 96 100 96 106 90", leftHand: [14, 82], rightHand: [106, 88] },
    think: { left: "M42 88 C32 96 26 96 22 92", right: "M78 88 C76 80 70 74 66 70", leftHand: [22, 90], rightHand: [66, 68] },
    happy: { left: "M42 88 C26 84 20 68 22 56", right: "M78 88 C94 84 100 68 98 56", leftHand: [22, 54], rightHand: [98, 54] },
    oops: { left: "M42 88 C30 80 32 66 40 58", right: "M78 88 C90 80 88 66 80 58", leftHand: [40, 56], rightHand: [80, 56] }
};

const DETECTIVE_MOUTHS = {
    idle: "M52 58 q8 7 16 0",
    search: "M54 59 h12",
    think: "M53 60 q7 -4 14 0",
    happy: "M50 56 q10 12 20 0 Z",
    oops: "M55 60 q5 -6 10 0 q-5 6 -10 0"
};

// The detective is a magnifying glass in a deerstalker cap.
export function Detective({ mood = "idle", size = 120, className }) {
    const arms = DETECTIVE_ARMS[mood] ?? DETECTIVE_ARMS.idle;
    const mouth = DETECTIVE_MOUTHS[mood] ?? DETECTIVE_MOUTHS.idle;
    return (
        <svg {...svgProps(`gd-detective gd-detective--${mood} ${className ?? ""}`, size)}>
            <g fill="none" stroke={INK} strokeWidth="5" strokeLinecap="round">
                <path d={arms.left} />
                <path d={arms.right} />
                <path d="M54 100 C50 108 46 110 40 112" />
                <path d="M66 100 C70 108 74 110 80 112" />
            </g>
            <ellipse cx="38" cy="113" rx="10" ry="5" fill={CREAM} stroke={INK} strokeWidth="3" />
            <ellipse cx="82" cy="113" rx="10" ry="5" fill={CREAM} stroke={INK} strokeWidth="3" />
            <rect x="52" y="74" width="16" height="30" rx="7" fill="#C8402E" stroke={INK} strokeWidth="4" />
            <circle cx="60" cy="50" r="28" fill={CREAM} stroke={INK} strokeWidth="6" />
            <path d="M42 38 a22 22 0 0 1 14 -10" stroke="#DCD0F5" strokeWidth="5" fill="none" strokeLinecap="round" />
            <path d="M32 30 C36 14 84 14 88 30 Z" fill="#B7D9A1" stroke={INK} strokeWidth="4" strokeLinejoin="round" />
            <path d="M28 31 h64" stroke={INK} strokeWidth="5" strokeLinecap="round" />
            <PieEye x={51} y={46} closed={mood === "think"} />
            <PieEye x={69} y={46} closed={mood === "happy"} />
            <path d={mouth} stroke={INK} strokeWidth="3" fill={mood === "happy" ? INK : "none"} strokeLinecap="round" />
            <Glove x={arms.leftHand[0]} y={arms.leftHand[1]} />
            <Glove x={arms.rightHand[0]} y={arms.rightHand[1]} />
            {mood === "think" && <text x="96" y="30" fontSize="22" fontWeight="800" fill={INK}>?</text>}
            {mood === "oops" && <path d="M92 24 l6 -6 M100 30 l8 -2 M96 38 l7 4" stroke={INK} strokeWidth="3" strokeLinecap="round" />}
        </svg>
    );
}

// Covy (COVID-19): a round germ with little knobs, matcha green.
export function Covy({ size = 96, className }) {
    const knobs = Array.from({ length: 8 }, (_, i) => (i * Math.PI) / 4);
    return (
        <svg {...svgProps(`gd-virus gd-covy ${className ?? ""}`, size)}>
            {knobs.map((angle) => {
                const [x1, y1] = [60 + Math.cos(angle) * 30, 62 + Math.sin(angle) * 30];
                const [x2, y2] = [60 + Math.cos(angle) * 42, 62 + Math.sin(angle) * 42];
                return (
                    <g key={angle}>
                        <line x1={x1} y1={y1} x2={x2} y2={y2} stroke={INK} strokeWidth="4" />
                        <circle cx={x2} cy={y2} r="6" fill="#B7D9A1" stroke={INK} strokeWidth="3" />
                    </g>
                );
            })}
            <circle cx="60" cy="62" r="32" fill="#B7D9A1" stroke={INK} strokeWidth="5" />
            <PieEye x={50} y={58} />
            <PieEye x={70} y={58} />
            <path d="M54 74 h12" stroke={INK} strokeWidth="3" strokeLinecap="round" />
        </svg>
    );
}

// Fuzzy outline for the two Fluffy siblings.
function fuzzPath(cx, cy, radius, spikes, depth) {
    const points = Array.from({ length: spikes * 2 }, (_, i) => {
        const angle = (i * Math.PI) / spikes;
        const r = i % 2 === 0 ? radius + depth : radius;
        return `${(cx + Math.cos(angle) * r).toFixed(1)},${(cy + Math.sin(angle) * r).toFixed(1)}`;
    });
    return `M${points.join(" L")} Z`;
}

// Fluffy A (Influenza A): a big, quick peach fluffball. Fluffy B is the smaller, sleepier sibling.
export function Fluffy({ variant = "A", size = 96, className }) {
    const isA = variant === "A";
    const radius = isA ? 34 : 28;
    return (
        <svg {...svgProps(`gd-virus gd-fluffy gd-fluffy--${variant} ${className ?? ""}`, size)}>
            <path d={fuzzPath(60, 64, radius, isA ? 16 : 13, 7)} fill={isA ? "#FFC28C" : "#DCD0F5"}
                stroke={INK} strokeWidth="4" strokeLinejoin="round" />
            <PieEye x={isA ? 49 : 51} y={60} closed={!isA} />
            <PieEye x={isA ? 71 : 69} y={60} closed={!isA} />
            <path d={isA ? "M54 76 h12" : "M55 75 q5 3 10 0"} stroke={INK} strokeWidth="3" fill="none" strokeLinecap="round" />
            {!isA && <text x="86" y="34" fontSize="16" fontWeight="800" fill={INK}>z</text>}
        </svg>
    );
}

export function VirusMascot({ mascot, size }) {
    if (mascot === "covy") return <Covy size={size} />;
    return <Fluffy variant={mascot === "fluffyB" ? "B" : "A"} size={size} />;
}

// Flasky: the GERM LAB! logo — a round-bottom flask with a bubbling butter-yellow potion.
export function Flasky({ size = 64, className }) {
    return (
        <svg {...svgProps(`lab-flasky ${className ?? ""}`, size)}>
            <circle cx="44" cy="18" r="5" fill={CREAM} stroke={INK} strokeWidth="3" />
            <circle cx="72" cy="10" r="4" fill={CREAM} stroke={INK} strokeWidth="3" />
            <path d="M48 26 h24 v24 l22 34 a20 20 0 0 1 -17 30 h-34 a20 20 0 0 1 -17 -30 l22 -34 z"
                fill={CREAM} stroke={INK} strokeWidth="5" strokeLinejoin="round" />
            <path d="M33 84 q14 -8 27 0 q13 8 27 0 l5 8 a16 16 0 0 1 -14 22 h-36 a16 16 0 0 1 -14 -22 z"
                fill="#FFDA78" stroke={INK} strokeWidth="4" strokeLinejoin="round" />
            <path d="M44 26 h32" stroke={INK} strokeWidth="5" strokeLinecap="round" />
            <PieEye x={52} y={96} />
            <PieEye x={68} y={96} />
            <path d="M55 106 q5 4 10 0" stroke={INK} strokeWidth="3" fill="none" strokeLinecap="round" />
        </svg>
    );
}
