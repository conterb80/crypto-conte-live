"""Synthetic policy adapter only; not a frozen investment strategy."""
from engine import validate, ASSETS
from phase4_sim import replay

def targets_from_prefix(series, policy, assets=ASSETS):
    times=validate(series,assets)
    targets={}
    for i,t in enumerate(times):
        prefix={s:tuple(series[s][:i+1]) for s in assets}
        target=policy(prefix)
        if target is not None and target not in assets:
            raise ValueError('invalid policy target')
        targets[t]=target
    return targets

def audit_prefix(series, policy, assets=ASSETS):
    full=targets_from_prefix(series,policy,assets)
    for i,t in enumerate(full):
        truncated={s:series[s][:i+1] for s in assets}
        if targets_from_prefix(truncated,policy,assets)[t]!=full[t]:
            raise ValueError('prefix inconsistency')
    return full

def synthetic_policy(prefix):
    bars=prefix['BTC']
    return 'BTC' if len(bars)>=2 and bars[-1].c>bars[-2].c else None

def synthetic_replay(series, **kwargs):
    return replay(series,audit_prefix(series,synthetic_policy),**kwargs)
