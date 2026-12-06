"""Detectors consume only dates/values/coverage and parameters, never ground truth."""
import math
import statistics
from datetime import date, timedelta


def ewma_step(previous, value, smoothing):
    return smoothing*value+(1-smoothing)*previous


def cusum_step(previous, standardized_value, reference):
    return max(0.0, previous+standardized_value-reference)


def run(days, config):
    method=config['method'];window=config['window'];limit=config['threshold']
    if method not in ('z','ewma','cusum') or window<2 or limit<=0:
        raise ValueError('Unsupported method or invalid window/threshold.')
    if method=='ewma' and not 0<config['lambda']<=1:
        raise ValueError('EWMA lambda must be in (0,1].')
    if method=='cusum' and config['reference']<0:
        raise ValueError('CUSUM reference must be nonnegative.')
    if any(date.fromisoformat(b['date'])-date.fromisoformat(a['date']) != timedelta(days=1) for a,b in zip(days,days[1:])):
        raise ValueError('Detector input must preserve every consecutive calendar day.')
    values=[d['value'] if d['coverage']=='complete' else None for d in days]
    state=None;age=0;calibration=None;output=[]
    for i,day in enumerate(days):
        value=values[i]
        history=values[max(0,i-window):i] if method=='z' else values[:window] if i>=window else values[:i]
        reason='insufficient_history' if i<window else 'incomplete_history' if any(v is None for v in history) else None
        if reason is None:
            if method=='z':
                mu,sd=statistics.mean(history),statistics.stdev(history)
            else:
                if calibration is None: calibration=(statistics.mean(history),statistics.stdev(history))
                mu,sd=calibration
            if sd==0: reason='zero_variance'
        else:
            mu=sd=None
        if value is None:
            reason='current_unavailable'
        signal=upper=None;alarm=None;reset=False
        if reason is None:
            z=(value-mu)/sd
            if method=='z':
                signal=z;upper=limit
            elif method=='ewma':
                state=mu if state is None else state
                state=ewma_step(state,value,config['lambda']);age+=1
                signal=state
                upper=mu+limit*sd*math.sqrt(config['lambda']/(2-config['lambda'])*(1-(1-config['lambda'])**(2*age)))
            else:
                state=cusum_step(state or 0,z,config['reference'])
                signal=state;upper=limit
            alarm=signal>upper
            if method=='cusum' and alarm:
                state=0;reset=True
        elif method!='z':
            state=None;age=0;reset=True
        output.append({'date':day['date'],'value':value,'coverage':day['coverage'],'baseline_mean':mu,'baseline_sample_sd':sd,
            'signal':signal,'threshold':upper,'detected':alarm,'reason':reason,'reset':reset,
            'state_after':state,'state_age':age})
    return output
