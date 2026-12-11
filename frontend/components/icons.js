// Line icons for the Scientific Minimalism design (24 × 24 grid, 1.6 px stroke).
// Plain data, so tests can check that every navigation icon exists; Icon.jsx draws them.
// Each icon is a list of SVG elements: [tag, attributes].
export const ICONS = {
    tracker: [["path", { d: "M3 3v18h18" }], ["path", { d: "m7 14 4-4 3 3 5-6" }]],
    detective: [["circle", { cx: 11, cy: 11, r: 7 }], ["path", { d: "m20 20-3.5-3.5" }]],
    map: [["path", { d: "M9 4 3 6v14l6-2 6 2 6-2V4l-6 2-6-2Z" }], ["path", { d: "M9 4v14M15 6v14" }]],
    surveillance: [["path", { d: "M3 12h4l3-8 4 16 3-8h4" }]],
    research: [["path", { d: "M9 3h6M10 3v6l-5.6 9.8A1.5 1.5 0 0 0 5.7 21h12.6a1.5 1.5 0 0 0 1.3-2.2L14 9V3" }], ["path", { d: "M7.5 15h9" }]],
    menu: [["path", { d: "M4 7h16M4 12h16M4 17h16" }]],
    close: [["path", { d: "M6 6l12 12M18 6 6 18" }]],
    info: [["circle", { cx: 12, cy: 12, r: 9 }], ["path", { d: "M12 11v5M12 8v.01" }]],
    alert: [["path", { d: "M12 4 2.5 20h19L12 4Z" }], ["path", { d: "M12 10v4M12 17v.01" }]],
    loading: [["circle", { cx: 12, cy: 12, r: 9 }], ["path", { d: "M12 7v5l3 2" }]]
};
