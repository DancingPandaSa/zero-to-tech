"""Standalone research SVGs and a local interactive lag teaching tool."""
import json
from html import escape
from research.surveillance.charts import document, panel, path_segments


def figures(dates, series, results):
    files = {}
    for mode in ('raw','trailing7','difference1'):
        body = '<text class="note" x="24" y="76">Blue Pearson; orange Spearman; x = lag -14 to +14. Positive lag: symptom t precedes laboratory t+k.</text>'
        body += '<text class="note" x="24" y="95">Every coefficient uses at least 30 pairs. Gaps remain unavailable; no preferred lag is selected.</text>'
        n = 0
        for symptom in (k for k in series if k.startswith('symptom.') and k.endswith('.patients')):
            for target in ('COVID19','FLU_A','FLU_B'):
                rows = [r for r in results if r['symptom']==symptom and r['laboratory']==f'laboratory.{target}.positive_patients' and r['mode']==mode]
                left, top = 68, 150+n*190
                body += f'<text x="24" y="{top-20}" font-size="14">{escape(symptom)} / {target} positive patients — {mode}</text>'
                for value in (-1,0,1):
                    yy = top+60-value*60
                    body += f'<line x1="68" x2="1060" y1="{yy}" y2="{yy}" stroke="#ddd"/><text x="28" y="{yy}">{value}</text>'
                for method,color in [('pearson','#245daf'),('spearman','#c5791e')]:
                    body += f'<path d="{path_segments([r[method] for r in rows],lambda i:68+i/28*992,lambda v:top+60-v*60)}" fill="none" stroke="{color}" stroke-width="2"/>'
                for i in (0,7,14,21,28):
                    body += f'<text x="{68+i/28*992}" y="{top+140}" font-size="11" text-anchor="middle">{i-14}</text>'
                n += 1
        files['cross-correlation-'+mode+'.svg'] = document(1100,160+n*190,'Calendar-lag cross-correlations: '+mode,'Descriptive synthetic correlations; full rates, testing volumes and pair counts are in results.json.',body)
    body = '<text class="note" x="24" y="76">Predeclared lag 0 only; raw Pearson. Full lag/method/mode results retained. N/A gray.</text>'
    for i,symptom in enumerate(k for k in series if k.startswith('symptom.')):
        body += f'<text x="24" y="{120+i*40}">{escape(symptom)}</text>'
        for j,target in enumerate(('COVID19','FLU_A','FLU_B')):
            r = next(r for r in results if r['symptom']==symptom and r['laboratory']==f'laboratory.{target}.positive_patients' and r['mode']=='raw' and r['lag']==0)
            value=r['pearson']; color='#ddd' if value is None else f'rgb({int(245-max(0,value)*130)},{int(245-abs(value)*120)},{int(245-max(0,-value)*130)})'
            body += f'<rect x="{420+j*200}" y="{98+i*40}" width="195" height="34" fill="{color}"/><text x="{430+j*200}" y="{120+i*40}" font-size="13">{target}: {"N/A" if value is None else f"{value:.3f}"}; n={r["n_pairs"]}</text>'
    files['heatmap.svg'] = document(1100,550,'Zero-lag symptom-to-pathogen correlations','Fixed zero-lag view, not maximum correlations.',body)
    body = '<text class="note" x="24" y="76">Fever count vs COVID-19 positive patients: pair counts across all lags. Complete coverage only.</text>'
    for j,mode in enumerate(('raw','trailing7','difference1')):
        rows=[r for r in results if r['symptom']=='symptom.fever.patients' and r['laboratory']=='laboratory.COVID19.positive_patients' and r['mode']==mode]
        for i,r in enumerate(rows):
            x=80+i*33;y=120+j*190
            body += f'<rect x="{x}" y="{y+140-r["n_pairs"]*.7}" width="22" height="{r["n_pairs"]*.7}" fill="#245daf"/><text x="{x}" y="{y+155}" font-size="9">{r["lag"]}</text><text x="{x}" y="{y+135-r["n_pairs"]*.7}" font-size="9">{r["n_pairs"]}</text>'
        body += f'<text x="24" y="{110+j*190}">{mode}: valid pairs</text>'
    files['pair-counts.svg'] = document(1100,710,'Valid aligned observation-pair counts','Exact counts per lag; all combinations in results.json.',body)
    body='<text class="note" x="24" y="76">Same count units: gray fever patients (visit date), green COVID-19 positive patients (collection date). No causal meaning.</text>'
    for j,mode in enumerate(('raw','trailing7')):
        body += panel(16,100+j*240,1060,225,mode+' daily patient counts','patients',dates,
            [('Fever',series['symptom.fever.patients']['modes'][mode],'#8b97a7',''),('COVID-19',series['laboratory.COVID19.positive_patients']['modes'][mode],'#287348','')])
    files['overlay.svg']=document(1100,620,'Raw versus trailing-seven-day overlay','Separate visit and specimen dates; null gaps preserved.',body)
    return files


def interactive(dates, series, evidence, results):
    payload=json.dumps({'dates':dates,'series':series|evidence,'results':results},allow_nan=False).replace('</','<\\/')
    return ('''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Interactive synthetic lag research</title>
<style>body{font:16px system-ui;max-width:1100px;margin:24px auto;padding:16px}select{max-width:100%;margin:8px}td,th{padding:5px;text-align:left}svg{width:100%;border:1px solid #ddd}table{font-size:13px}p{line-height:1.5}</style>
<h1>Explore calendar lags</h1><p>ACTUAL SYNTHETIC RESEARCH DATA, retrospective only. Correlation does not establish causation or forecasting capability. Positive k pairs symptom t with lab t+k. No preferred lag.</p>
<label>Symptom<select id="symptom"></select></label><label>Lab measure<select id="lab"></select></label><label>Mode<select id="mode"><option>raw</option><option>trailing7</option><option>difference1</option></select></label>
<p><label>Lag <input id="lag" type="range" min="-14" max="14" value="0"></label><output id="value"></output></p><p id="stats" aria-live="polite"></p>
<p>Overlay scales each series separately to its own maximum absolute supported value (not common units). Blue: symptom t; orange: lab t+k. Missing dates break paths. Exact unscaled pairs follow.</p><svg id="plot" viewBox="0 0 1000 230" role="img" aria-label="Lag-aligned normalized series overlay"></svg><table><thead><tr><th>Symptom date t</th><th>Lab date t+k</th><th>Symptom value</th><th>Lab value</th></tr></thead><tbody id="pairs"></tbody></table><script>
const data='''+payload+''';
const $=id=>document.getElementById(id);for(const key of Object.keys(data.series)){const s=document.createElement('option');s.value=key;s.textContent=key;$(key.startsWith('symptom.')?'symptom':'lab').append(s)}
function render(){const s=$('symptom').value,l=$('lab').value,m=$('mode').value,k=Number($('lag').value);$('value').textContent=k+' calendar days';const r=data.results.find(r=>r.symptom===s&&r.laboratory===l&&r.mode===m&&r.lag===k);$('stats').textContent=`Pearson ${r.pearson??'N/A'}; Spearman ${r.spearman??'N/A'}; valid pairs ${r.n_pairs}; ${r.reason??'descriptive only'}. ${l.startsWith('notification.')?'OBSERVED EVIDENCE ONLY: unverified report-date feed, zero is no visible notification, not a complete zero.':''}`;
const x=data.series[s].modes[m],y=data.series[l].modes[m],lookup=new Map(data.dates.map((d,i)=>[d,y[i]]));const shifted=data.dates.map(d=>{const t=new Date(d+'T00:00:00Z');t.setUTCDate(t.getUTCDate()+k);return t.toISOString().slice(0,10)}),ys=shifted.map(d=>lookup.get(d)??null);
function path(v){const max=Math.max(1e-12,...v.filter(a=>a!==null).map(Math.abs));let open=false;return v.map((a,i)=>{if(a===null){open=false;return ''}const p=(open?'L':'M')+(20+i/(v.length-1)*960)+','+(115-a/max*90);open=true;return p}).join(' ')}
$('plot').innerHTML='<line x1="20" x2="980" y1="115" y2="115" stroke="#ddd"/>'+[[x,'#245daf'],[ys,'#c5791e']].map(([v,c])=>'<path d="'+path(v)+'" stroke="'+c+'" fill="none"/>').join('');$('pairs').innerHTML=data.dates.map((d,i)=>x[i]!==null&&ys[i]!==null?`<tr><td>${d}</td><td>${shifted[i]}</td><td>${x[i]}</td><td>${ys[i]}</td></tr>`:'').join('')}
for(const id of ['symptom','lab','mode','lag'])$(id).addEventListener('input',render);render();</script></html>''').encode()
