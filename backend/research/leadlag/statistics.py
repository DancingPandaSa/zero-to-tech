"""Calendar alignment, tied ranks and descriptive correlations."""
from datetime import date, timedelta
import math
import statistics

MIN_PAIRS = 30
LAGS = tuple(range(-14, 15))


def aligned_pairs(dates, x, y, lag):
    if len(dates) != len(x) or len(x) != len(y) or len(set(dates)) != len(dates):
        raise ValueError('Require equally sized arrays and unique dates.')
    target = dict(zip(dates, y))
    return [(day, (date.fromisoformat(day)+timedelta(days=lag)).isoformat(), value,
             target[(date.fromisoformat(day)+timedelta(days=lag)).isoformat()])
            for day, value in zip(dates, x) if value is not None
            and target.get((date.fromisoformat(day)+timedelta(days=lag)).isoformat()) is not None]


def ranks(values):
    """One-based average ranks for exact ties, on paired observations only."""
    order = sorted(range(len(values)), key=values.__getitem__)
    result = [0.0]*len(values)
    start = 0
    while start < len(order):
        end = start+1
        while end < len(order) and values[order[end]] == values[order[start]]:
            end += 1
        for i in order[start:end]:
            result[i] = (start+1+end)/2
        start = end
    return result


def pearson(x, y):
    if len(x) != len(y) or len(x) < 2:
        raise ValueError('Require at least two aligned observations.')
    mx, my = statistics.mean(x), statistics.mean(y)
    xx = sum((v-mx)**2 for v in x)
    yy = sum((v-my)**2 for v in y)
    if xx == 0 or yy == 0:
        return None
    return max(-1.0, min(1.0, sum((a-mx)*(b-my) for a,b in zip(x,y))/math.sqrt(xx*yy)))


def correlate(pairs, minimum=MIN_PAIRS):
    if minimum < 2:
        raise ValueError('Minimum pairs must be >= 2.')
    n = len(pairs)
    result = {'n_pairs': n, 'pearson': None, 'spearman': None, 'reason': None}
    if n < minimum:
        result['reason'] = 'insufficient_pairs'
        return result
    x, y = [p[2] for p in pairs], [p[3] for p in pairs]
    result['pearson'] = pearson(x,y)
    if result['pearson'] is None:
        result['reason'] = 'constant_series'
    else:
        result['spearman'] = pearson(ranks(x), ranks(y))
    return result


def difference(dates, values):
    result = [None]*len(values)
    for i in range(1,len(values)):
        if date.fromisoformat(dates[i])-date.fromisoformat(dates[i-1]) == timedelta(days=1) and values[i] is not None and values[i-1] is not None:
            result[i] = values[i]-values[i-1]
    return result
