"""Deterministic standalone SVG figures using only the Python standard library.

No external assets, plotting installs, interpolation or invented missing-value zeros.
"""
from html import escape
import math
from .analysis import LABELS, SYMPTOMS
from schemas.surveillance import PATHOGENS

COLORS={'COVID19':'#2b6b3f','FLU_A':'#ea580c','FLU_B':'#9a4b14',
        'fever':'#b32727','cough':'#286c42','sore_throat':'#7953a5','runny_nose':'#27758c','ili':'#374e73'}
STATUS_COLORS={'complete':'#cce7d5','partial':'#f4c887','missing':'#df9d9d','unknown':'#c7cdd5','outside_snapshot':'#434d5c'}


def document(width,height,title,description,body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">'
        f'<title id="title">{escape(title)}</title><desc id="desc">{escape(description)}</desc>'
        '<style>text{font-family:Arial,sans-serif;fill:#263346} .tick{font-size:11px;fill:#506174} .note{font-size:12px;fill:#506174}</style>'
        f'<rect width="{width}" height="{height}" fill="white"/><text x="24" y="30" font-size="20" font-weight="bold">{escape(title)}</text>'
        f'<text class="note" x="24" y="52">Synthetic data only. Descriptive research; no predictive capability or real-world epidemiological evidence.</text>{body}</svg>\n').encode()


def path_segments(values,x,y):
    parts=[];connected=False
    for index,value in enumerate(values):
        if value is None:
            connected=False
            continue
        parts.append(f'{"L" if connected else "M"}{x(index):.3f},{y(value):.3f}')
        connected=True
    return ' '.join(parts)


def panel(x0,y0,width,height,title,unit,dates,series,coverage=None):
    left,top=x0+52,y0+30;w,h=width-68,height-65
    known=[value for _,values,_,_ in series for value in values if value is not None]
    maximum=max(known,default=0)
    upper=max(.1,math.ceil(maximum*10)/10) if unit=='fraction' else max(4,math.ceil(maximum/4)*4)
    x=lambda index:left+index/max(1,len(dates)-1)*w
    y=lambda value:top+h-value/upper*h
    parts=[f'<text x="{x0+8}" y="{y0+18}" font-size="14" font-weight="bold">{escape(title)}</text>']
    if coverage:
        for index,status in enumerate(coverage):
            if status!='complete':
                parts.append(f'<rect x="{max(left,x(index)-w/max(1,len(dates)-1)/2):.3f}" y="{top}" width="{w/max(1,len(dates)-1):.3f}" height="{h}" fill="#fce9e5"><title>{escape(dates[index])}: {escape(status)} coverage</title></rect>')
    for tick in range(5):
        value=upper*tick/4;yy=y(value)
        label=f'{value*100:.0f}%' if unit=='fraction' else f'{value:g}'
        parts.append(f'<line x1="{left}" x2="{left+w}" y1="{yy:.3f}" y2="{yy:.3f}" stroke="#dce3eb" stroke-dasharray="3 4"/><text class="tick" x="{left-8}" y="{yy+4:.3f}" text-anchor="end">{label}</text>')
    count=3 if width<500 else 6
    indices=sorted({round((len(dates)-1)*i/count) for i in range(count+1)}) if dates else []
    for index in indices:
        parts.append(f'<text class="tick" x="{x(index):.3f}" y="{top+h+20}" text-anchor="middle">{dates[index][5:]}</text>')
    for label,values,color,dash in series:
        path=path_segments(values,x,y)
        parts.append(f'<path d="{path}" fill="none" stroke="{color}" stroke-width="{1.1 if label=="Daily" else 2.1}" stroke-dasharray="{dash}" stroke-linejoin="round"><title>{escape(label)}</title></path>')
    if not known:parts.append(f'<text class="note" x="{left+10}" y="{top+30}">No supported values</text>')
    return ''.join(parts)


def daily_figures(rows,catalog):
    dates=[row['date'] for row in rows];figures={}
    for measure,name in [('patients','symptom-counts.svg'),('rate','symptom-rates.svg')]:
        body='<text class="note" x="24" y="76">Thin gray: daily complete-data value. Colored: strict trailing 7-day mean. Shading: non-complete symptom feed.</text>'
        body+='<text class="note" x="24" y="95">Unshaded gaps can be zero denominators or unsupported 7-day windows. No missing values are interpolated.</text>'
        for index,key in enumerate(SYMPTOMS):
            entry=catalog[f'symptom.{key}.{measure}']
            body+=panel(16,110+index*220,1060,210,f'{LABELS[key]} — {"distinct patients" if measure=="patients" else "among definitely evaluated patients"}',
                entry['unit'],dates,[('Daily',entry['values'],'#9aa6b5',''),('7-day mean',entry['rolling_average_7d'],COLORS[key],'')],
                [row['symptom_coverage'] for row in rows])
        figures[name]=document(1100,1230,f'Symptom {"counts" if measure=="patients" else "rates"} by visit date',
            'Complete-feed daily series and strict seven-calendar-day means. Rates require a positive evaluated-patient denominator. Gaps remain unavailable.',body)
    body='<text class="note" x="24" y="76">Thin gray: daily. Colored: strict 7-day mean. Shading: non-complete collection feed; zero test denominators remain gaps.</text>'
    columns=[('positive_patients','Positive patients'),('definitive_items','Definitive test items'),('test_positivity','Positive / positive-or-negative test items')]
    for index,key in enumerate(PATHOGENS):
        for column,(metric,label) in enumerate(columns):
            entry=catalog[f'laboratory.{key}.{metric}']
            body+=panel(12+column*470,95+index*235,458,225,f'{LABELS[key]}: {label}',entry['unit'],dates,
                [('Daily',entry['values'],'#9aa6b5',''),('7-day mean',entry['rolling_average_7d'],COLORS[key],'')],[row['laboratory_coverage'] for row in rows])
    figures['laboratory-series.svg']=document(1440,820,'Laboratory evidence by specimen collection date',
        'Patient counts, definitive test-item volumes and test positivity are distinct units. Incomplete coverage is not zero. All statistics use latest revisions at the source snapshot.',body)
    return figures


def historical_figures(rows,historical):
    dates=[row['date'] for row in rows];body='<text class="note" x="24" y="76">Observed evidence only, NOT complete daily totals. Same collection dates, different information cutoffs.</text>'
    body+='<text class="note" x="24" y="95">Black dashed: source snapshot; orange: D+1 midnight; blue: D+3; green: D+7. Beyond-snapshot cutoffs stay missing.</text>'
    for index,target in enumerate(PATHOGENS):
        series=[('Snapshot observed',[row['laboratory'][target]['positive_patients']['observed_count'] for row in rows],'#263346','6 4')]
        for lag,color in [('1','#c16920'),('3','#4169a6'),('7','#28866e')]:
            values=[row['snapshots_by_days_after_day_start'][lag]['data']['laboratory'][target]['positive_patients']['observed_count']
                if row['snapshots_by_days_after_day_start'][lag]['data'] is not None else None for row in historical]
            series.append((f'D+{lag} observed',values,color,''))
        body+=panel(16,110+index*230,1060,220,LABELS[target]+' observed positive patients','patients',dates,series)
    figures={'historical-availability.svg':document(1100,840,'Observed evidence available at historical cutoffs',
        'Observed values are raw visible evidence, including genuine zero observations; they are not complete counts on unknown/partial feeds. Reporting delays and corrections change these curves mechanically.',body)}
    strips=[('Symptom feed at source snapshot',[row['symptom_coverage'] for row in rows]),
            ('Collection feed at source snapshot',[row['laboratory_coverage'] for row in rows])]
    for lag in ('1','3','7'):
        strips.append((f'Collection feed at D+{lag} midnight',[row['snapshots_by_days_after_day_start'][lag]['data']['laboratory_coverage']
            if row['snapshots_by_days_after_day_start'][lag]['data'] else 'outside_snapshot' for row in historical]))
    body='<text class="note" x="24" y="77">Green complete · amber partial · red missing · gray unknown · dark outside source snapshot</text>'
    for index,(label,statuses) in enumerate(strips):
        yy=105+index*72;body+=f'<text x="24" y="{yy}" font-size="13">{escape(label)}</text>'
        for i,status in enumerate(statuses):
            body+=f'<rect x="{24+i*1050/len(dates):.3f}" y="{yy+10}" width="{1050/len(dates):.3f}" height="30" fill="{STATUS_COLORS[status]}"><title>{dates[i]}: {status}</title></rect>'
    for i in sorted({0,len(dates)//3,2*len(dates)//3,len(dates)-1}):
        body+=f'<text class="tick" x="{24+i*1050/len(dates):.3f}" y="{105+len(strips)*72}" text-anchor="{"end" if i==len(dates)-1 else "start"}">{dates[i]}</text>'
    figures['coverage-timeline.svg']=document(1100,520,'Independent feed coverage and historical ascertainment',
        'A presence of laboratory rows never establishes feed completeness. Historical metadata, including right censoring, is preserved.',body)
    return figures


def delay_figure(audit):
    largest=max(audit['first_finalized_delay_values_hours']+audit['latest_finalized_delay_values_hours'],default=0)
    bins=list(range(0,max(96,(math.floor(largest/12)+1)*12)+12,12));body='<text class="note" x="24" y="77">One observation per logical result; panels share times across targets. Histograms are not independent clinical samples.</text>'
    for index,key in enumerate(['first_finalized_delay_values_hours','latest_finalized_delay_values_hours']):
        values=audit[key];counts=[sum(a<=value<b for value in values) for a,b in zip(bins,bins[1:])]
        assert sum(counts)==len(values), "Histogram failed to conserve logical results."
        maximum=max(1,max(counts,default=0));left=70+index*530;top=125;w=450;h=250
        body+=f'<text x="{left}" y="110" font-size="14">{"First" if index==0 else "Latest"} finalized availability after collection (hours)</text>'
        for i,count in enumerate(counts):
            x=left+i*w/len(counts);height=count/maximum*h
            body+=f'<rect x="{x:.3f}" y="{top+h-height:.3f}" width="{w/len(counts)-8:.3f}" height="{height:.3f}" fill="#4169a6"/><text class="tick" x="{x+18:.3f}" y="{top+h-height-7:.3f}">{count}</text><text class="tick" x="{x:.3f}" y="{top+h+20}">{bins[i]}–{bins[i+1]}</text>'
        body+=f'<text class="note" x="{left}" y="{top+h+42}">Equal 12-hour half-open bins; includes indeterminate finalized results.</text>'
    return document(1130,455,'Reporting-delay distributions', 'Collection-to-availability delay, including result reporting and later corrections. Pending and cancelled uncollected orders have no collection delay.',body)
