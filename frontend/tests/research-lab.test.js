import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,readdirSync} from 'node:fs';
import {researchNumber,researchFraction,researchPath} from '../lib/research-lab.js';
import {siteData} from '../data/siteData.js';

test('research presentation preserves unavailable values, zero and explicit denominators',()=>{
    assert.equal(researchNumber(null),'N/A'); assert.equal(researchNumber(0),'0');
    assert.equal(researchFraction({numerator:0,denominator:0,value:null}),'0 / 0 · N/A');
    assert.equal(researchFraction({numerator:1,denominator:4,value:.25}),'1 / 4 · 25.0%');
    assert.equal(researchPath([0,1,null,3],i=>i,v=>v),'M0,0 L1,1  M3,3');
});
test('navigation preserves existing routes and adds one separate Research Lab',()=>{
    for(const path of ['/dashboard','/detective','/map','/surveillance','/research']) assert.ok(siteData.navigation.some(n=>n.path===path));
    assert.equal(siteData.navigation.filter(n=>n.path==='/research').length,1);
});
test('research sections fetch through shared client and do not implement statistical algorithms',()=>{
    for(const name of readdirSync('components/research').filter(n=>n.endsWith('.jsx'))){
        const source=readFileSync('components/research/'+name,'utf8');
        assert.doesNotMatch(source,/\bfetch\s*\(|localhost:|127\.0\.0\.1|Math\.sqrt|statistics\./);
    }
    const source=readFileSync('components/research/ResearchLab.jsx','utf8');
    assert.match(source,/not a validated clinical prediction, forecasting or outbreak early-warning system/);
    assert.match(source,/next\/dynamic/);
});
test('research API client uses configuration, standard errors and in-flight sharing',async()=>{
    process.env.NEXT_PUBLIC_API_URL='http://example.test';
    const {getResearchLab}=await import('../lib/api.js?research-lab-test');
    const original=globalThis.fetch;let calls=0;
    globalThis.fetch=async(url,options)=>{
        calls++;assert.equal(url.origin,'http://example.test');assert.equal(url.searchParams.get('lag'),'-2');
        assert.ok(options.headers['X-Request-ID']);return new Response(JSON.stringify({data:{exact:0}}),{status:200});
    };
    try{
        const [a,b]=await Promise.all([getResearchLab('time-machine',{lag:-2}),getResearchLab('time-machine',{lag:-2})]);
        assert.deepEqual(a,b);assert.equal(calls,1);
        await assert.rejects(()=>getResearchLab('../bad'),/Unknown research section/);
    }finally{globalThis.fetch=original;}
});
