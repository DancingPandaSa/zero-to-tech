import React, { act } from 'react';
import { createRoot } from 'react-dom/client';
import { ResearchChart, ResearchState, ResearchSection, Cards, Select } from '../../components/research/Shared.jsx';
import reset from '../../css/reset.css';
import tokens from '../../css/tokens.css';
import cartoon from '../../css/cartoon.css';
import research from '../../css/research-lab.css';
import DataExplorer from '../../components/research/DataExplorer.jsx';

const style = document.createElement('style'); style.textContent = reset + tokens + cartoon + research; document.head.append(style);

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const results = [];
let observed = 0, disconnected = 0;
globalThis.ResizeObserver = class {
    observe(node) { if (!(node instanceof Element)) throw new Error('Observer target is not an Element'); observed++; }
    disconnect() { disconnected++; }
};
const props = { title: 'Regression chart', unit: 'Patients', points: [{ date: '2026-06-18', a: 0, b: null }, { date: '2026-06-19', a: 3, b: 1 }],
    series: [{ key: 'a', label: 'Primary', color: '#286C89' }, { key: 'b', label: 'Secondary', color: '#B4501A' }], markers: [false, true] };
const assert = (condition, message) => { if (!condition) throw new Error(message); };
async function test(name, run) {
    const node = document.createElement('div'); document.querySelector('#fixtures').append(node);
    const root = createRoot(node);
    try { await run(node, element => act(() => root.render(element))); results.push({ name, pass: true }); }
    catch (error) { results.push({ name, pass: false, error: error.message }); }
    finally { await act(() => root.unmount()); node.remove(); }
}
async function run() {
    await test('Empty chart mounts and transitions in both directions', async (node, render) => {
        await render(<ResearchChart {...props} points={[]} />);
        assert(node.textContent.includes('No chart observations'), 'Empty explanation missing');
        await render(<ResearchChart {...props} />); assert(node.querySelector('svg'), 'Populated chart missing');
        await render(<ResearchChart {...props} points={[]} />);
        assert(node.textContent.includes('No chart observations'), 'Return to empty failed');
    });
    await test('All unavailable values remain N/A with an explanation', async (node, render) => {
        await render(<ResearchChart {...props} points={[{ date: '2026-06-18', a: null, b: null }]} />);
        assert(node.textContent.includes('No supported values'), 'Unavailable explanation missing');
        assert(node.querySelector('td') && node.textContent.includes('N/A'), 'Null table evidence missing');
    });
    await test('Hidden primary and all-hidden states remove detection markers', async (node, render) => {
        await render(<ResearchChart {...props} />);
        assert(node.querySelectorAll('circle').length === 1, 'Source marker missing');
        const buttons = node.querySelectorAll('.rl-legend button');
        await act(() => buttons[0].click()); assert(node.querySelectorAll('circle').length === 0, 'Hidden primary marker remains');
        assert(node.querySelector('path').getAttribute('stroke-dasharray') === '5 4', 'Secondary style changed');
        await act(() => buttons[1].click()); assert(node.textContent.includes('All series are hidden'), 'Hidden explanation missing');
        await act(() => buttons[0].click()); assert(node.querySelectorAll('circle').length === 1, 'Marker restore failed');
        assert(node.querySelector('[clip-path]'), 'Plot clipping missing');
        assert(node.querySelectorAll('tbody tr').length === 2, 'Table lost source rows');
    });
    await test('Null splits the path while genuine zero and exact table values survive', async (node, render) => {
        await render(<ResearchChart {...props} points={[{date:'1',a:0,b:1},{date:'2',a:null,b:2},{date:'3',a:3,b:3}]} />);
        const path = node.querySelector('path').getAttribute('d');
        assert((path.match(/M/g) || []).length === 2, 'Missing value connected');
        assert(node.querySelector('tbody').textContent.includes('N/A'), 'Null became zero');
        assert(node.querySelector('tbody tr td:nth-child(2)').textContent === '0', 'True zero lost');
    });
    await test('Loading, error, empty and healthy states mount', async (node, render) => {
        const child = () => <p>Healthy section</p>;
        for (const [state, text] of [[{loading:true},'Loading research results'],[{error:{message:'Test failure',requestId:'regression-id'}},'regression-id'],[{result:{data:{}}},'No research results'],[{result:{data:{ok:true}}},'Healthy section']]) {
            await render(<ResearchState state={state}>{child}</ResearchState>); assert(node.textContent.includes(text), 'State missing: ' + text);
        }
    });
    await test('Unavailable catalog section does not mount its child and healthy sections recover', async (node, render) => {
        const child = <p>Healthy section loaded</p>;
        await render(<ResearchSection available={{status:'unavailable',message:'Validated artifact unavailable.'}}>{child}</ResearchSection>);
        assert(node.querySelector('[role="alert"]') && !node.textContent.includes('Healthy section loaded'), 'Unavailable section mounted child');
        await render(<ResearchSection available={{status:'available'}}>{child}</ResearchSection>);
        assert(node.textContent.includes('Healthy section loaded'), 'Healthy section did not recover');
    });
    await test('Research charts and legends fit mobile and tablet containers', async (node, render) => {
        for (const width of [320,375,768]) {
            node.style.width = width + 'px';
            await render(<div className="research-lab"><section className="cartoon-card rl-section">
                <Select label="Observation series" value="fever" onChange={()=>{}} options={[{id:'fever',label:'Fever patients'}]} />
                <Cards items={[["Logical laboratory items",1706],["Supported days in selected series",179]]} />
                <ResearchChart {...props} series={[props.series[0],{...props.series[1],label:'Trailing seven-day mean'}]} />
            </section></div>);
            const offenders = [...node.querySelectorAll('*')].filter(e=>e.getBoundingClientRect().right>node.getBoundingClientRect().right+2).map(e=>e.tagName+'.'+(e.getAttribute('class')||''));
            assert(node.scrollWidth<=width+2, `Overflow at ${width}: ${offenders.slice(0,12).join(', ')}`);
        }
    });
    await test('Full Data Explorer fits mobile with actual service response fixtures', async (node, render) => {
        const originalFetch = globalThis.fetch;
        globalThis.fetch = async () => new Response(JSON.stringify(__RESEARCH_FIXTURES__.explorer), {status:200});
        try {
            for (const width of [288,343,736]) {
                node.style.width=width+'px';
                await render(<div className="research-lab"><section className="cartoon-card rl-section"><DataExplorer catalog={__RESEARCH_FIXTURES__.catalog.data} /></section></div>);
                await act(async()=>{await new Promise(resolve=>setTimeout(resolve,180));});
                const edge=node.getBoundingClientRect().right;
                const offenders=[...node.querySelectorAll('*')].filter(e=>e.getBoundingClientRect().right>edge+2).map(e=>e.tagName+'.'+(e.getAttribute('class')||''));
                assert(node.scrollWidth<=width+2, `Overflow at content width ${width}: ${offenders.slice(0,15).join(', ')}`);
            }
        } finally {globalThis.fetch=originalFetch;}
    });
    results.push({ name: 'Observer setup and cleanup balance', pass: observed > 0 && observed === disconnected, observed, disconnected });
    document.querySelector('#results').textContent = JSON.stringify({ passed: results.filter(r => r.pass).length, total: results.length, results }, null, 2);
    document.title = results.every(r => r.pass) ? 'PASS: mounted React regressions' : 'FAIL: mounted React regressions';
}
run();
