import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';

function luminance(hex) {
    const rgb=hex.match(/[\da-f]{2}/gi).map(c=>parseInt(c,16)/255).map(c=>c<=.04045?c/12.92:((c+.055)/1.055)**2.4);
    return rgb[0]*.2126+rgb[1]*.7152+rgb[2]*.0722;
}
const css=readFileSync('css/research-lab.css','utf8');
const tokens=readFileSync('css/tokens.css','utf8');
const line=css.match(/--color-influenza-line:\s*(#[\da-f]+)/i)[1];
const color=name=>tokens.match(new RegExp('--color-'+name+':\\s*(#[\\da-f]+)','i'))[1];
for(const background of ['paper','cream','butter']) {
    test(`Research-only influenza marks exceed 3:1 contrast on ${background}`,()=>{
        const a=luminance(line),b=luminance(color(background));
        assert.ok((Math.max(a,b)+.05)/(Math.min(a,b)+.05)>=3);
    });
}
test('Research contrast override stays scoped without changing shared page tokens',()=>{
    assert.match(css,/^\.research-lab\s*\{\s*--color-influenza-line:/);
    assert.match(tokens,/--color-influenza-line:\s*#e8833a/i);
});
