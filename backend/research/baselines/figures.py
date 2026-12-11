"""Standalone scientific SVGs, reusing existing research rendering conventions."""
from research.surveillance.charts import document, panel


def figures(series):
    output = {}
    for key, entry in series.items():
        body = '<text class="note" x="24" y="76">Gray: daily; blue: historical mean; orange: mean + 2 SD; red: mean + 3 SD.</text>'
        body += '<text class="note" x="24" y="95">Dots: strict threshold exceedances (2 SD orange, 3 SD red). Strip: green baseline available, gray unavailable. Gaps remain unfilled.</text>'
        for j, (window, points) in enumerate(entry['windows'].items()):
            dates = [p['date'] for p in points]
            tracks = [('Daily', [p['value'] for p in points], '#9aa6b5', ''),
                      ('Mean', [p['mean'] for p in points], '#245daf', ''),
                      ('2 SD', [p['thresholds']['2']['upper'] for p in points], '#c5791e', '4 3'),
                      ('3 SD', [p['thresholds']['3']['upper'] for p in points], '#b32727', '4 3')]
            # Mark exceedances at their actual daily values, without connecting across other days.
            chart = panel(16, 110+j*230, 1060, 220, f"{entry['label']} — preceding {window} days", entry['unit'], dates, tracks)
            import math
            upper = max(v for _, vs, _, _ in tracks for v in vs if v is not None)
            upper = max(.1, math.ceil(upper*10)/10) if entry['unit']=='fraction' else max(4, math.ceil(upper/4)*4)
            for i, p in enumerate(points):
                if p['thresholds']['2']['exceeded']:
                    color = '#b32727' if p['thresholds']['3']['exceeded'] else '#c5791e'
                    chart += f'<circle cx="{68+i/(len(points)-1)*992:.3f}" cy="{110+j*230+30+155-p["value"]/upper*155:.3f}" r="3" fill="{color}"><title>{p["date"]}: {p["value"]}</title></circle>'
            for i, p in enumerate(points):
                color = '#cce7d5' if p['reason'] is None else '#c7cdd5'
                chart += f'<rect x="{68+i/(len(points)-1)*992:.3f}" y="{110+j*230+25}" width="5.45" height="4" fill="{color}"><title>{p["date"]}: baseline {p["reason"] or "available"}</title></rect>'
            body += chart
        output[key+'.svg'] = document(1100, 830, entry['label']+' statistical baselines', 'Retrospective synthetic observations; null historical means and thresholds indicate baseline unavailable.', body)
    return output
