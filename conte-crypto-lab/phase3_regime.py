"""Descriptive market conditions, provisional thresholds, no trading signals."""
import argparse
import json
import math
import statistics
from pathlib import Path
from phase3_analysis import load, describe

def classify(report):
    markets=report['markets']
    returns=[m['return_24h_pct'] for m in markets.values()]
    vols=[m['hourly_log_volatility_24h_pct'] for m in markets.values()]
    if not returns or not all(math.isfinite(x) for x in returns+vols):
        raise ValueError('invalid metrics')
    breadth=sum(x>0 for x in returns)/len(returns)
    median=statistics.median(returns)
    if breadth>=.7 and median>=1:
        direction='bullish'
    elif breadth<=.3 and median<=-1:
        direction='bearish'
    elif abs(median)<1:
        direction='sideways'
    else:
        direction='mixed'
    volatility=statistics.median(vols)
    return dict(schema=1,mode='descriptive_only',thresholds='provisional_v1',
        direction=direction,positive_fraction=breadth,median_return_pct=median,
        median_hourly_volatility_pct=volatility,
        volatility_label='high' if volatility>=1 else 'below_provisional_high_threshold',
        strategy_execution=False,real_orders=False,last_open_ms=report['last_open_ms'])

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--root',type=Path,required=True)
    p.add_argument('--first',required=True)
    p.add_argument('--last',required=True)
    a=p.parse_args()
    print(json.dumps(classify(describe(load(a.root,a.first,a.last))),indent=2,allow_nan=False))
