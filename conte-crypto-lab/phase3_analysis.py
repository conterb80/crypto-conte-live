"""Phase 3: offline descriptive analytics, no signals or orders."""
import argparse
import json
import math
import statistics
from pathlib import Path
from collector import audit, read
from engine import ASSETS, Bar, validate

def load(root, first, last):
    state = audit(root, first, last)
    if not state['complete']:
        raise ValueError('incomplete or invalid archive')
    series = {s: [] for s in ASSETS}
    for day in state['days']:
        doc = read(Path(root)/(day['date_utc']+'.json'), day['date_utc'])
        if doc['sha256'] != day['sha256']:
            raise ValueError('archive changed during read')
        for s in ASSETS:
            series[s].extend(Bar(r[0], *map(float,r[1:6])) for r in doc['markets'][s])
    validate(series)
    return series

def describe(series):
    times = validate(series)
    if len(times) < 48:
        raise ValueError('at least 48 closed hourly bars required')
    def change(b):
        return 100*(b[-1].c/b[-25].c-1)
    btc = change(series['BTC'])
    markets = {}
    for s,b in series.items():
        logs = [math.log(y.c)-math.log(x.c) for x,y in zip(b[-25:-1],b[-24:])]
        prior = sum(x.v for x in b[-48:-24])
        recent = sum(x.v for x in b[-24:])
        markets[s] = dict(return_24h_pct=change(b),
            relative_btc_24h_pp=change(b)-btc,
            hourly_log_volatility_24h_pct=100*statistics.stdev(logs),
            volume_24h_base=recent,
            volume_change_pct=100*(recent/prior-1) if prior>0 else None)
    return dict(schema=1, mode='descriptive_only', strategy_execution=False,
        real_orders=False, first_ms=times[0], last_open_ms=times[-1],
        bars_per_asset=len(times), markets=markets)

if __name__ == '__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--root',type=Path,required=True)
    p.add_argument('--first',required=True)
    p.add_argument('--last',required=True)
    a=p.parse_args()
    print(json.dumps(describe(load(a.root,a.first,a.last)),indent=2,allow_nan=False))
