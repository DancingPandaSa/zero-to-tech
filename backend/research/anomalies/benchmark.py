"""Independent generator. Never reads or writes the surveillance datasets."""
from datetime import date, timedelta
import random
from .labels import EVENTS

DAYS = 180
SPLIT_SEEDS = {'development':540100, 'evaluation':540900}


def generate():
    scenarios=[]
    for split,base in SPLIT_SEEDS.items():
        for serial,(kind,intervals) in enumerate(EVENTS.items()):
            seed=base+serial
            rng=random.Random(seed)
            days=[]
            for i in range(DAYS):
                day=date(2030,1,1)+timedelta(days=i)
                value=rng.gauss(20,2)
                volume=100
                if kind=='weekday':
                    value += 6 if day.weekday()<5 else -6
                if kind=='volume_change':
                    volume=100 if i<90 else 160
                    value *= volume/100
                if kind=='low_count':
                    value=sum(rng.random()<.02 for _ in range(20))
                if kind=='zero_variance':
                    value=20
                if any(start<=i<=end for start,end in intervals):
                    if kind=='spike': value+=12
                    elif kind=='gradual': value+=(i-89)*.25
                    elif kind=='persistent_small': value+=1
                    elif kind=='low_count': value+=2
                    elif kind=='zero_variance': value+=3
                    else: value+=5
                status='complete'
                if kind=='missing_period' and 96<=i<=104: status='missing'
                if kind=='missing_period' and 140<=i<=142: status='unknown'
                if kind=='partial_coverage' and 96<=i<=104: status='partial'
                days.append({'date':day.isoformat(),'observed_value':value if status not in ('missing','unknown') else None,
                    'value':value if status=='complete' else None,'coverage':status,'encounter_volume':volume})
            events=[{'event_id':f'{split}-{kind}-{j}', 'start_date':days[start]['date'],'end_date':days[end]['date']} for j,(start,end) in enumerate(intervals)]
            scenarios.append({'scenario_id':split+'-'+kind,'split':split,'kind':kind,'seed':seed,
                'unit':'simulated continuous signal' if kind!='low_count' else 'simulated count',
                'days':days,'events':events})
    return {'synthetic':True,'benchmark_version':'controlled-anomalies-v1','days_per_scenario':DAYS,'split_seeds':SPLIT_SEEDS,'scenarios':scenarios}
