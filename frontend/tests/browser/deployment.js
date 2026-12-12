// Runs in a real browser against a static export and same-origin, History-disabled API proxy.
import * as api from "../../lib/api.js";
import { createUuidV4 } from "../../lib/uuid.js";

const results = [];
const requests = [];
const nativeFetch = globalThis.fetch;
globalThis.fetch = async (url, options) => {
    const response = await nativeFetch(url, options);
    requests.push({path:new URL(url).pathname, status:response.status, validId:/^[0-9a-f]{32}$/.test(options.headers["X-Request-ID"])});
    return response;
};
const assert = (value, message) => { if (!value) throw new Error(message); };
const wait = async (predicate, message) => {
    const until = Date.now() + 20000;
    while (Date.now() < until) { if (predicate()) return; await new Promise(resolve => setTimeout(resolve, 50)); }
    throw new Error(message);
};
async function check(name, run) {
    try { await run(); results.push({name, pass:true}); }
    catch (error) { results.push({name, pass:false, error:error.message}); }
    const row = document.createElement("p");
    row.textContent = `${results.at(-1).pass ? "PASS" : "FAIL"}: ${name}${results.at(-1).error ? " · "+results.at(-1).error : ""}`;
    document.querySelector("#results").append(row);
}
const frame = document.querySelector("iframe");
async function page(route, ready) {
    if(frame.contentWindow.__deploymentErrors) assert(frame.contentWindow.__deploymentErrors.length===0,"Browser errors: "+frame.contentWindow.__deploymentErrors.join("; "));
    frame.src = route;
    await new Promise((resolve,reject) => {frame.onload=resolve;frame.onerror=reject;});
    await wait(() => ready(frame.contentDocument), "Exported page did not reach its loaded state: "+route);
    assert(!frame.contentDocument.body.textContent.includes("crypto.randomUUID is not a function"), "Original UUID error returned");
    const links=[...frame.contentDocument.querySelectorAll('nav[aria-label="Main"] a')];
    assert(links.length === 5, "Navigation destinations changed");
    return frame.contentDocument;
}
function button(doc, text) { return [...doc.querySelectorAll("button")].find(b => b.textContent.trim() === text); }
async function run() {
    document.querySelector("#context").textContent = JSON.stringify({secureContext:isSecureContext,randomUUID:typeof crypto?.randomUUID,getRandomValues:typeof crypto?.getRandomValues});
    await check("Cryptographic UUID v4 in the actual browser context", () => assert(/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/.test(createUuidV4()),"Invalid UUID"));
    await check("History is disabled; no public History mutations", async () => assert((await api.getHistorySession()).status === "disabled", "History must stay disabled"));
    await check("Analysis endpoint returns a real synthetic result", async () => assert((await api.analyzeSymptoms({message:"I have a cough for two days.",answers:{},context:{duration_days:null}})).symptoms,"Analysis absent"));
    await check("Knowledge and research-note APIs respond", async () => {
        await api.getTestInformation();await api.getPreventionInformation();await api.getCovidpredResearch();
    });
    await check("Surveillance summary, symptoms, trends and linked outcomes respond", async () => {
        const bundle=await api.getSurveillanceDashboard();
        assert(bundle.summary.meta && bundle.trends.data.points?.length > 0,"Surveillance data absent");
        const filters=bundle.summary.meta.filters;
        const outcome=await api.getSurveillanceOutcomes({start_date:filters.start_date,end_date:filters.end_date,selection:"total_symptomatic",follow_up_days:7});
        assert(outcome && typeof outcome === "object","Outcome data absent");
    });
    for (const tab of ["catalog","explorer","baseline","time-machine","anomaly"]) {
        await check("Research API: "+tab, async () => assert((await api.getResearchLab(tab)).data,"Research payload missing"));
    }
    await check("Standard backend errors retain status, code and request ID", async () => {
        try {await api.getResearchLab("explorer",{series:"not-a-series"});throw new Error("Invalid series accepted");}
        catch(e) {assert(e instanceof api.ApiError && e.status === 422 && e.code && e.requestId,"Error contract changed");}
    });
    await check("Home static page and five navigation links", () => page("/",d=>d.querySelector("h1")));
    await check("Virus Tracker renders local data and SVG figures", () => page("/dashboard",d=>d.querySelectorAll("svg").length >= 2 && d.body.textContent.includes("Positivity")));
    await check("Infection Map renders its three local synthetic ward examples", () => page("/map",d=>d.querySelectorAll(".ward").length === 3 && d.querySelectorAll(".ward-room").length > 0));
    await check("Germ Detective submits and renders analysis with History off", async () => {
        const doc=await page("/detective",d=>d.querySelector("textarea"));
        await wait(()=>doc.querySelectorAll(".gd-examples button").length>0,"Example missing");
        doc.querySelector(".gd-examples button").click();
        await wait(()=>!doc.querySelector('button[type="submit"]').disabled,"Submit remained disabled");
        doc.querySelector('button[type="submit"]').click();
        await wait(()=>doc.querySelector(".gd-clues"),"Analysis result not rendered");
        assert(!doc.body.textContent.includes("crypto.randomUUID is not a function"),"Draft UUID failed");
    });
    await check("Symptom Watch renders real snapshot and both trend charts", () => page("/surveillance",d=>d.querySelectorAll(".sw-trend-svg").length === 2 && d.querySelector("#snapshot-title")));
    await check("Symptom Watch display navigator and visit filter work", async () => {
        const doc=frame.contentDocument;const filteredResponses=[];const original=frame.contentWindow.fetch;frame.contentWindow.fetch=async (...args)=>{const response=await original(...args);if(String(args[0]).includes("visit_type=outpatient"))filteredResponses.push(response.status);return response;};const preset=button(doc,"7D");assert(preset,"Preset missing");preset.click();
        await wait(()=>preset.getAttribute("aria-pressed")==="true","Navigator did not update");
        const select=[...doc.querySelectorAll("select")].find(s=>[...s.options].some(o=>o.value==="outpatient"));
        assert(select,"Visit filter missing");select.value="outpatient";select.dispatchEvent(new frame.contentWindow.Event("change",{bubbles:true}));
        await new Promise(resolve=>setTimeout(resolve,50));button(doc,"Apply filters").click();
        await wait(()=>filteredResponses.length >= 3 && filteredResponses.every(status=>status===200) && doc.querySelectorAll(".sw-trend-svg").length===2 && select.value==="outpatient","Filtered charts not loaded");
    });
    await check("Research Lab Data Explorer renders figures", () => page("/research",d=>d.querySelector(".rl-chart svg")));
    for (const tab of ["Baseline Lab","Time Machine","Anomaly Lab"]) {
        await check("Research rendered tab: "+tab, async () => {
            const doc=frame.contentDocument;const control=button(doc,tab);assert(control,"Tab missing");control.click();
            await wait(()=>control.getAttribute("aria-pressed")==="true" && doc.querySelector(".rl-chart svg") && !doc.body.textContent.includes("Opening the research"),"Research figures missing");
        });
    }
    await check("Every observed API request carries the unchanged trace header", () => assert(requests.length>=15 && requests.every(r=>r.validId),"Missing/invalid request trace"));
    await check("No uncaught exceptions, rejections or console errors on final page",()=>assert(frame.contentWindow.__deploymentErrors?.length===0,"Browser errors recorded"));
    const passed=results.filter(r=>r.pass).length;
    document.querySelector("#summary").textContent=`${passed}/${results.length} checks passed; ${requests.length} real API responses; HTTPS is a separate acceptance gate.`;
    document.title=`${passed===results.length ? "PASS" : "FAIL"}: deployment UUID browser checks`;
}
run();
