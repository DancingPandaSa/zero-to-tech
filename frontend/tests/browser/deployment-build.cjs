// Builds only a test page into an existing temporary static-export copy. Never an app route.
const path = require("node:path");
const fs = require("node:fs");
const {webpack} = require("next/dist/compiled/webpack/webpack");
const output = process.argv[2];
if (!output || !path.isAbsolute(output)) throw new Error("Pass an absolute temporary export directory");
webpack({mode:"development",context:path.resolve(__dirname,"../.."),entry:"./tests/browser/deployment.js",
    output:{path:output,filename:"deployment-test.js"},devtool:false,
    plugins:[new webpack.DefinePlugin({"process.env.NEXT_PUBLIC_API_URL":"globalThis.location.origin"})]},(error,stats)=>{
    if(error||stats.hasErrors()){console.error(error||stats.toString({all:false,errors:true}));process.exitCode=1;return;}
    // Instrument temporary copies only; capture uncaught and console errors without suppressing them.
    const probe = '<script>window.__deploymentErrors=[];window.addEventListener("error",e=>window.__deploymentErrors.push(e.message));window.addEventListener("unhandledrejection",e=>window.__deploymentErrors.push(String(e.reason)));const originalConsoleError=console.error;console.error=function(...args){window.__deploymentErrors.push(args.map(String).join(" "));originalConsoleError.apply(console,args)};</script>';
    for (const name of fs.readdirSync(output).filter(name=>name.endsWith(".html") && name!=="deployment-test.html")) {
        const file=path.join(output,name);const html=fs.readFileSync(file,"utf8");
        if(!html.includes("__deploymentErrors")) fs.writeFileSync(file,html.replace("<head>","<head>"+probe));
    }
    fs.writeFileSync(path.join(output,"deployment-test.html"),'<!doctype html><html lang="en"><meta charset="utf-8"><title>Deployment UUID browser checks</title><h1>Deployment UUID browser checks</h1><p id="context"></p><p id="summary">Running…</p><div id="results"></div><iframe title="Actual exported application page" width="1100" height="700"></iframe><script src="deployment-test.js"></script></html>');
    console.log("Built test-only deployment browser checks.");
});
