"""Standalone controlled-benchmark figures, separate from the dashboard."""
from html import escape
import math
from research.surveillance.charts import document, path_segments


def plot(y0, title, unit, days, tracks, events, detections):
    left,top,width,height=70,y0+28,990,180
    known=[v for _,values,_ in tracks for v in values if v is not None]
    low=min(0,min(known,default=0));high=max(1,max(known,default=1))
    pad=(high-low)*.08;low-=pad;high+=pad
    x=lambda i:left+i/max(1,len(days)-1)*width
    y=lambda v:top+height-(v-low)/(high-low)*height
    parts=[f'<text x="24" y="{y0+16}" font-size="14">{escape(title)} ({escape(unit)})</text>']
    for event in events:
        indices=[i for i,d in enumerate(days) if event['start_date']<=d['date']<=event['end_date']]
        if indices:
            a,b=indices[0],indices[-1]
            parts.append(f'<rect x="{x(a)-2.8:.3f}" y="{top}" width="{x(b)-x(a)+5.6:.3f}" height="{height}" fill="#fff0c2"/>')
    for i,d in enumerate(days):
        if d['coverage']!='complete':
            parts.append(f'<rect x="{x(i)-2.8:.3f}" y="{top}" width="5.6" height="{height}" fill="#d6dbe1"><title>{d["date"]}: {d["coverage"]}</title></rect>')
    for j in range(5):
        value=low+j*(high-low)/4;yy=y(value)
        parts.append(f'<line x1="{left}" x2="{left+width}" y1="{yy:.2f}" y2="{yy:.2f}" stroke="#ddd"/><text x="62" y="{yy+4:.2f}" text-anchor="end" font-size="10">{value:.2f}</text>')
    for label,values,color in tracks:
        parts.append(f'<path d="{path_segments(values,x,y)}" fill="none" stroke="{color}" stroke-width="1.6"><title>{escape(label)}</title></path>')
    signal=tracks[0][1]
    for i,flag in enumerate(detections):
        if flag and signal[i] is not None:
            parts.append(f'<circle cx="{x(i):.2f}" cy="{y(signal[i]):.2f}" r="3.3" fill="#b32727"><title>{days[i]["date"]}: detected</title></circle>')
    for i in (0,45,90,135,len(days)-1):
        parts.append(f'<text x="{x(i):.2f}" y="{top+height+18}" font-size="10" text-anchor="middle">{days[i]["date"]}</text>')
    return ''.join(parts)


def figures(benchmark,labels,configs,traces,results):
    files={};links=[]
    for scenario in benchmark['scenarios']:
        if scenario['split']!='evaluation':
            continue
        sid=scenario['scenario_id'];days=scenario['days'];events=labels['scenarios'][sid]
        for config in configs:
            cid=config['id'];trace=traces[sid][cid]
            body='<text class="note" x="24" y="76">CONTROLLED BENCHMARK. Gold: labelled anomaly; gray: unavailable coverage; red dots: statistical detection.</text>'
            body+='<text class="note" x="24" y="95">Top blue: observation; green: historical mean. Bottom blue: method signal; orange: strict upper threshold.</text>'
            body+=plot(115,'Observed values and historical baseline',scenario['unit'],days,
                [('Observed',[p['value'] for p in trace],'#245daf'),('Baseline',[p['baseline_mean'] for p in trace],'#287348')],events,[p['detected'] for p in trace])
            body+=plot(365,config['method'].upper()+' signal and decision threshold','raw signal units' if config['method']=='ewma' else 'standardized units',days,
                [('Signal',[p['signal'] for p in trace],'#245daf'),('Threshold',[p['threshold'] for p in trace],'#c5791e')],events,[p['detected'] for p in trace])
            result=next(r for r in results if r['scenario_id']==sid and r['configuration']['id']==cid)
            summary=', '.join('N/A' if e['detected'] is None else f'{e["delay_calendar_days"]} days' if e['detected'] else 'not detected' for e in result['events']) or 'no labelled events'
            body+=f'<text x="24" y="630" font-size="12">Within-event first-detection delay: {escape(summary)}. Unavailable days: {result["unavailable_days"]}.</text>'
            name=sid+'--'+cid+'.svg'
            files[name]=document(1100,660,sid+' / '+cid,'Held-out controlled synthetic benchmark, not clinical performance.',body)
            links.append(f'<li><a href="{name}">{escape(sid)} / {escape(cid)}</a></li>')
    files['charts.html']=('<!doctype html><html lang="en"><meta charset="utf-8"><title>Controlled anomaly figures</title><h1>Held-out controlled benchmark figures</h1><p>Synthetic algorithm verification only; no clinical performance or forecasting claim. Every prespecified configuration is shown.</p><ul>'+''.join(links)+'</ul></html>').encode()
    return files
