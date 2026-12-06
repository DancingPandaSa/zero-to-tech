"""Preceding-calendar-window statistics with explicit availability contracts."""
import statistics

WINDOWS = (14, 28, 56)
MULTIPLIERS = (2, 3)


def baseline(values, index, window):
    """Require a full, supported preceding window; never include the evaluation day."""
    if window < 2 or not 0 <= index < len(values):
        raise ValueError('Require window >= 2 and a valid evaluation index.')
    history = values[max(0, index-window):index]
    supported = [v for v in history if v is not None]
    reason = 'insufficient_history' if index < window else 'incomplete_history' if len(supported) < window else None
    result = {'historical_n': len(supported), 'required_n': window, 'reason': reason,
              'mean': None, 'median': None, 'sample_sd': None, 'z_score': None,
              'z_unavailable_reason': None, 'thresholds': {}}
    if reason is None:
        result.update(mean=statistics.mean(history), median=statistics.median(history), sample_sd=statistics.stdev(history))
        current = values[index]
        result['z_unavailable_reason'] = 'current_unavailable' if current is None else 'zero_sd' if result['sample_sd'] == 0 else None
        if result['z_unavailable_reason'] is None:
            result['z_score'] = (current-result['mean'])/result['sample_sd']
    else:
        result['z_unavailable_reason'] = reason
    for k in MULTIPLIERS:
        upper = result['mean']+k*result['sample_sd'] if reason is None else None
        result['thresholds'][str(k)] = {'upper': upper, 'exceeded': values[index] > upper if upper is not None and values[index] is not None else None}
    return result


def evaluate(dates, values, window):
    return [{'date': day, 'value': values[i], 'history_start': dates[i-window] if i >= window else None,
             'history_end': dates[i-1] if i else None, **baseline(values, i, window)} for i, day in enumerate(dates)]


def summarize(points, multiplier):
    flags = [p['thresholds'][str(multiplier)]['exceeded'] for p in points]
    n = sum(f is not None for f in flags)
    exceeded = sum(f is True for f in flags)
    return {'days': len(points), 'evaluable_days': n, 'unavailable_days': len(points)-n,
            'exceedances': exceeded, 'exceedance_proportion': exceeded/n if n else None,
            'proportion_numerator': exceeded, 'proportion_denominator': n,
            'zero_sd_baselines': sum(p['sample_sd'] == 0 for p in points),
            'current_unavailable': sum(p['value'] is None for p in points),
            'insufficient_history': sum(p['reason'] == 'insufficient_history' for p in points),
            'incomplete_history': sum(p['reason'] == 'incomplete_history' for p in points)}
