// Test-only bundle; uses installed Next tooling and never adds an application route.
const fs = require('node:fs');
const path = require('node:path');
const { webpack } = require('next/dist/compiled/webpack/webpack');
const { spawnSync } = require('node:child_process');
const backend = path.resolve(__dirname, '../../../backend');
const fixture = spawnSync(path.resolve(backend, '../.venv/bin/python'), ['-c',
    "import json; from services.research_lab_service import response; from schemas.research_lab import LabQuery; print(json.dumps({s:response(s,LabQuery(),'browser-fixture') for s in ('catalog','explorer')}))"], { cwd: backend, encoding: 'utf8' });
if (fixture.status !== 0) throw new Error(fixture.stderr);
const output = process.argv[2] || '/tmp/phase56-browser-tests';
webpack({ mode: 'development', context: path.resolve(__dirname, '../..'),
    entry: './tests/browser/research-components.jsx', output: { path: output, filename: 'tests.js' },
    module: { rules: [{ test: /\.jsx$/, exclude: /node_modules/, use: path.join(__dirname, 'jsx-loader.cjs') },
        { test: /\.css$/, type: 'asset/source' }] },
    plugins: [new webpack.DefinePlugin({ __RESEARCH_FIXTURES__: fixture.stdout.trim(), 'process.env.NEXT_PUBLIC_API_URL': JSON.stringify('http://research-fixture.test') })],
    devtool: false }, (error, stats) => {
    if (error || stats.hasErrors()) { console.error(error || stats.toString({ all: false, errors: true })); process.exitCode = 1; return; }
    fs.writeFileSync(path.join(output, 'index.html'), '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Research component regressions</title><body><h1>Mounted React regressions</h1><pre id="results">Running…</pre><main id="fixtures"></main><script src="tests.js"></script></body></html>');
    console.log('Test-only browser bundle: ' + output);
});
