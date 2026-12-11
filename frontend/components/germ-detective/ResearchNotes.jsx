"use client";

import { useState } from "react";
import SourceList from "./SourceList.jsx";
import { calibrationRows, formatRate, stackDots, toPercent } from "./researchChart.js";

const RATE_DOMAIN = [0, 1];
const AUROC_DOMAIN = [0.7, 0.95];
// AUROC values closer than this share a column (a dot histogram; exact values are in the table view).
// 0.0075 keeps 8–10px dots apart even on a 375px screen.
const SEED_STACK_STEP = 0.0075;
const AXIS_TICKS = [0, 0.25, 0.5, 0.75, 1];

function StatTile({ label, value, ci }) {
    return (
        <div className="gd-stat">
            <p className="gd-stat__label">{label}</p>
            <p className="gd-stat__value">{value.toFixed(3).replace(/0$/, "")}</p>
            {ci && <p className="gd-stat__ci">95% CI {ci[0].toFixed(3)}–{ci[1].toFixed(3)}</p>}
        </div>
    );
}

// Dumbbell rows: per score band, the average score vs. the share that really tested positive.
function CalibrationChart({ t, rows, labelId }) {
    const [active, setActive] = useState(null);
    return (
        <figure className="gd-calibration" aria-labelledby={labelId}>
            <ul className="gd-legend" aria-hidden="true">
                <li><span className="gd-legend__dot gd-legend__dot--score" />{t.modelSaid}</li>
                <li><span className="gd-legend__dot gd-legend__dot--observed" />{t.actually}</li>
            </ul>
            <div className="gd-calibration__rows">
                {rows.map((row) => {
                    const score = toPercent(row.score, RATE_DOMAIN);
                    const observed = toPercent(row.observed, RATE_DOMAIN);
                    const description = `${t.band} ${row.band}, ${row.n.toLocaleString()} ${t.people}: ` +
                        `${t.modelSaid} ${formatRate(row.score)}, ${t.actually} ${formatRate(row.observed)}`;
                    return (
                        <div key={row.key} className={`gd-dumbbell ${active === row.key ? "is-active" : ""}`}
                            tabIndex={0} role="img" aria-label={description}
                            onPointerEnter={() => setActive(row.key)} onPointerLeave={() => setActive(null)}
                            onFocus={() => setActive(row.key)} onBlur={() => setActive(null)}>
                            <p className="gd-dumbbell__label">
                                <strong>{row.band}</strong> <span>{row.n.toLocaleString()} {t.people}</span>
                            </p>
                            <div className="gd-dumbbell__track" aria-hidden="true">
                                {AXIS_TICKS.map((tick) => <span key={tick} className="gd-dumbbell__grid" style={{ left: `${tick * 100}%` }} />)}
                                <span className="gd-dumbbell__bar"
                                    style={{ left: `${Math.min(score, observed)}%`, width: `${Math.abs(observed - score)}%` }} />
                                <span className="gd-dumbbell__dot gd-dumbbell__dot--score" style={{ left: `${score}%` }} />
                                <span className="gd-dumbbell__dot gd-dumbbell__dot--observed" style={{ left: `${observed}%` }} />
                                <span className="gd-dumbbell__value" style={{ left: `${observed}%` }}>{formatRate(row.observed)}</span>
                            </div>
                            {active === row.key && (
                                <div className="gd-tooltip" role="presentation" aria-hidden="true">
                                    <p><strong>{formatRate(row.score)}</strong> <span className="gd-tooltip__key gd-tooltip__key--score" />{t.modelSaid}</p>
                                    <p><strong>{formatRate(row.observed)}</strong> <span className="gd-tooltip__key gd-tooltip__key--observed" />{t.actually}</p>
                                </div>
                            )}
                        </div>
                    );
                })}
            </div>
            <div className="gd-axis" aria-hidden="true">
                {AXIS_TICKS.map((tick) => <span key={tick} style={{ left: `${tick * 100}%` }}>{tick * 100}%</span>)}
            </div>
            <details className="gd-table-view">
                <summary>{t.showTable}<span className="gd-visually-hidden">: {t.calibrationHeading}</span></summary>
                <table>
                    <caption className="gd-visually-hidden">{t.calibrationHeading}</caption>
                    <thead><tr><th scope="col">{t.band}</th><th scope="col">n</th><th scope="col">{t.modelSaid}</th>
                        <th scope="col">{t.actually}</th><th scope="col">{t.gap}</th></tr></thead>
                    <tbody>
                        {rows.map((row) => (
                            <tr key={row.key}><th scope="row">{row.band}</th><td>{row.n.toLocaleString()}</td>
                                <td>{formatRate(row.score)}</td><td>{formatRate(row.observed)}</td><td>×{row.gap.toFixed(1)}</td></tr>
                        ))}
                    </tbody>
                </table>
            </details>
        </figure>
    );
}

function SeedStrip({ t, spread, paperAuroc, labelId }) {
    const dots = stackDots(spread.aurocs, SEED_STACK_STEP);
    const levels = Math.max(...dots.map((dot) => dot.level)) + 1;
    return (
        <figure className="gd-seeds" aria-labelledby={labelId}>
            <div className="gd-seeds__track" style={{ height: `${levels * 12 + 28}px` }} aria-hidden="true">
                <span className="gd-seeds__paper" style={{ left: `${toPercent(paperAuroc, AUROC_DOMAIN)}%` }}>{t.paperMarker}</span>
                {dots.map((dot, index) => (
                    <span key={index} className="gd-seeds__dot" title={dot.value.toFixed(4)}
                        style={{ left: `${toPercent(dot.x, AUROC_DOMAIN)}%`, bottom: `${dot.level * 12 + 4}px` }} />
                ))}
            </div>
            <div className="gd-axis" aria-hidden="true">
                {[0.7, 0.75, 0.8, 0.85, 0.9, 0.95].map((tick) => (
                    <span key={tick} style={{ left: `${toPercent(tick, AUROC_DOMAIN)}%` }}>{tick.toFixed(2)}</span>))}
            </div>
            <figcaption className="gd-hint">{t.seedAxis}</figcaption>
            <details className="gd-table-view">
                <summary>{t.showTable}<span className="gd-visually-hidden">: {t.seedHeading}</span></summary>
                <p>{spread.aurocs.map((value) => value.toFixed(4)).join(" · ")}</p>
            </details>
        </figure>
    );
}

function Takeaways({ t, rows }) {
    // The two most common score bands make the point with the most people behind it.
    const [common, next] = [...rows].sort((a, b) => b.n - a.n);
    const withText = (row) => ({ ...row, observedText: formatRate(row.observed) });
    const pair = next ? [common, next].sort((a, b) => b.score - a.score).map(withText) : null;
    return (
        <>
            <h3>{t.takeawaysHeading}</h3>
            <ul className="gd-takeaways">
                {pair && <li>{t.calibrationTakeaway(pair[0], pair[1])}</li>}
                {t.takeaways.map((item) => <li key={item}>{item}</li>)}
            </ul>
        </>
    );
}

function Body({ t, sourcesText, data }) {
    const rows = calibrationRows(data.calibration);
    const spread = data.reproduction_seed_spread;
    return (
        <div className="gd-research__body">
            <p>{t.intro}</p>
            <div className="gd-stats">
                <StatTile label={t.tiles.paper} value={data.auroc.paper} ci={data.auroc.paper_ci95} />
                <StatTile label={t.tiles.rescored} value={data.auroc.rescored} ci={data.auroc.rescored_ci95} />
                <StatTile label={t.tiles.later} value={data.auroc.later_period} />
            </div>
            <p className="gd-hint">{t.aurocHint}</p>

            <h3 id="gd-calibration-heading">{t.calibrationHeading}</h3>
            <p>{t.calibrationIntro(data.test.n, data.test.dates)}</p>
            <CalibrationChart t={t} rows={rows} labelId="gd-calibration-heading" />

            <h3 id="gd-seeds-heading">{t.seedHeading}</h3>
            <p>{t.seedIntro(spread.seeds, spread.min.toFixed(2), spread.median.toFixed(2), spread.max.toFixed(2))}</p>
            <SeedStrip t={t} spread={spread} paperAuroc={data.auroc.paper} labelId="gd-seeds-heading" />

            <Takeaways t={t} rows={rows} />
            <p className="gd-hint">{t.modelCard}</p>
            <SourceList t={sourcesText} sources={data.sources} topic={t.heading} />
        </div>
    );
}

// Collapsed by default; the notes are fetched only the first time they are opened.
export default function ResearchNotes({ t, loader }) {
    const [state, setState] = useState({ data: null, error: null, requested: false });
    const r = t.research;

    function onToggle(event) {
        if (!event.currentTarget.open || state.requested) return;
        setState({ data: null, error: null, requested: true });
        loader()
            .then((data) => setState({ data, error: null, requested: true }))
            .catch((error) => setState({ data: null, requested: false,
                error: { code: error.code ?? "UNKNOWN", requestId: error.requestId ?? null } }));
    }

    return (
        <section className="gd-panel gd-research" aria-labelledby="gd-research-heading">
            <details onToggle={onToggle}>
                <summary><h2 id="gd-research-heading">{r.heading}</h2></summary>
                {state.error && (
                    <p className="gd-note" role="status">
                        {state.error.code === "RESEARCH_NOT_AVAILABLE" ? r.notGenerated : r.error} ({state.error.code})
                    </p>
                )}
                {!state.error && !state.data && <p className="gd-note" role="status">{r.loading}</p>}
                {state.data && <Body t={r} sourcesText={t} data={state.data} />}
            </details>
        </section>
    );
}
