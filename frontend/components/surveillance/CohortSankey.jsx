import { countText, outcomeColor, wrapLabel } from "../../lib/cohort-outcomes.js";

export default function CohortSankey({ layout, onInspect }) {
    const activate = (event, detail) => {
        if (event.key === "Enter" || event.key === " ") { event.preventDefault(); onInspect(detail); }
    };
    return <>
        <p className="sw-note">Flow width represents observed patients on one shared scale. Focus, hover or tap a node or flow for its exact count. On a small screen, pan the diagram or switch to bars.</p>
        <div className="co-sankey-scroll" tabIndex={0} role="region" aria-label="Cohort Sankey diagram, scroll horizontally to see every column">
            <svg className="co-sankey" viewBox={`0 0 ${layout.width} ${layout.height}`} data-pixels-per-patient={layout.scale} role="group" aria-label="Observed cohort through follow-up stages to exclusive laboratory outcomes">
                <desc>Every flow and node uses the same pixels-per-patient scale. Zero-count nodes have no visible area; all categories remain in the legend and data table.</desc>
                {layout.links.map((link) => {
                    const detail = { kind: "link", label: `${link.sourceLabel} → ${link.targetLabel}`, count: link.value };
                    return <path key={link.id} data-flow-source={link.source} data-flow-target={link.target} data-patients={link.value} d={link.path} fill={outcomeColor(link.target)} className="co-flow" tabIndex={0} role="button"
                        aria-label={`${detail.label}: ${countText(link.value)} observed patients`}
                        onPointerEnter={() => onInspect(detail)} onFocus={() => onInspect(detail)} onClick={() => onInspect(detail)} onKeyDown={(event) => activate(event, detail)}>
                        <title>{detail.label}: {countText(link.value)} observed patients</title>
                    </path>;
                })}
                {layout.nodes.map((node) => {
                    const lines = wrapLabel(node.label);
                    const detail = { kind: "node", label: node.label, count: node.observed_count, outcomeId: node.layer === "outcome" ? node.id.replace("outcome:", "") : null };
                    return <g key={node.id} tabIndex={0} role="button" aria-label={`${node.label}: ${countText(node.observed_count)} observed patients`}
                        onPointerEnter={() => onInspect(detail)} onFocus={() => onInspect(detail)} onClick={() => onInspect(detail)} onKeyDown={(event) => activate(event, detail)}>
                        <title>{node.label}: {countText(node.observed_count)} observed patients</title>
                        <rect data-node-id={node.id} data-patients={node.observed_count} x={node.x} y={node.y} width={node.width} height={node.height} fill={outcomeColor(node.id)} />
                        <text className="co-node-label" x={node.x + node.width + 10} y={node.y + node.height / 2 - lines.length * 8} aria-hidden="true">
                            {lines.map((line, index) => <tspan key={index} x={node.x + node.width + 10} dy={index === 0 ? 0 : 16}>{line}</tspan>)}
                            <tspan x={node.x + node.width + 10} dy="16" className="co-node-count">{countText(node.observed_count)} observed</tspan>
                        </text>
                    </g>;
                })}
            </svg>
        </div>
    </>;
}
