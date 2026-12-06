"""Prespecified experimental parameters; no held-out tuning."""
CONFIGURATIONS = [
    *[{'id': f'z_w{w}_h{h}', 'method': 'z', 'window': w, 'threshold': h} for w in (14,28) for h in (2,3)],
    *[{'id': f'ewma_w28_l{str(lam).replace(".", "")}', 'method': 'ewma', 'window':28, 'lambda':lam, 'threshold':3} for lam in (.2,.4)],
    *[{'id': f'cusum_w28_k05_h{h}', 'method':'cusum', 'window':28, 'reference':.5, 'threshold':h} for h in (4,5)]
]
