// Compact KPI strip: one bordered strip of label / value / detail cells.
// Values arrive already formatted (presentation only, no calculation here) and are static: no
// count-up animation. The detail line carries the denominator, so a rate never appears alone.
// items: [{ id, label, value, detail?, note?, series?: { color, dash } }]. value may be a node, e.g. an
// em dash with an accessible name when a complete count is unavailable.
export default function KpiStrip({ label, items }) {
    return (
        <dl className="gl-kpi" aria-label={label}>
            {items.map((item) => (
                <div key={item.id} className="gl-kpi__item">
                    <dt className="gl-kpi__label">
                        {item.series && <SeriesSwatch {...item.series} />}
                        {item.label}
                    </dt>
                    <dd className="gl-kpi__value">{item.value}</dd>
                    {item.detail && <dd className="gl-kpi__detail">{item.detail}</dd>}
                    {item.note && <dd className="gl-kpi__detail">{item.note}</dd>}
                </div>
            ))}
        </dl>
    );
}

// Line sample matching the chart (colour + dash), so identity never rests on colour alone.
// Wider samples (width 28) keep long dash patterns recognisable.
export function SeriesSwatch({ color, dash, width = 16 }) {
    return (
        <svg className="gl-swatch" width={width} height="8" aria-hidden="true" focusable="false">
            <line x1="0" x2={width} y1="4" y2="4" stroke={color} strokeWidth="2" strokeDasharray={dash} />
        </svg>
    );
}
