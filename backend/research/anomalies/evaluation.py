"""Point and event accounting solely for labelled independent benchmark data."""
from datetime import date


def fraction(numerator, denominator):
    return {'numerator':numerator,'denominator':denominator,'value':numerator/denominator if denominator else None}


def score(trace, events):
    counts={key:0 for key in ('tp','fp','tn','fn')}
    unavailable=0
    for point in trace:
        truth=any(e['start_date']<=point['date']<=e['end_date'] for e in events)
        flag=point['detected']
        if flag is None:
            unavailable+=1
        else:
            counts['tp' if truth and flag else 'fn' if truth else 'fp' if flag else 'tn']+=1
    event_results=[]
    for event in events:
        points=[p for p in trace if event['start_date']<=p['date']<=event['end_date']]
        supported=[p for p in points if p['detected'] is not None]
        hits=[p for p in supported if p['detected']]
        first=hits[0]['date'] if hits else None
        event_results.append({**event,'evaluable_days':len(supported),'unavailable_days':len(points)-len(supported),
            'detected':bool(hits) if supported else None,'first_detection_date':first,
            'delay_calendar_days':(date.fromisoformat(first)-date.fromisoformat(event['start_date'])).days if first else None})
    detected=sum(e['detected'] is True for e in event_results)
    eligible=sum(e['detected'] is not None for e in event_results)
    return {**counts,'evaluable_days':sum(counts.values()),'unavailable_days':unavailable,
        'precision':fraction(counts['tp'],counts['tp']+counts['fp']),
        'recall':fraction(counts['tp'],counts['tp']+counts['fn']),
        'false_positive_rate':fraction(counts['fp'],counts['fp']+counts['tn']),
        'event_detection_rate':fraction(detected,eligible),
        'all_event_detection_fraction':fraction(detected,len(events)),
        'unavailable_events':len(events)-eligible,'events':event_results}
