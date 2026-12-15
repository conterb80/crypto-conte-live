"""Read-only unified report; no signals, simulation or orders."""
import argparse
import json
from pathlib import Path
from datetime import datetime, timezone
from phase3_analysis import load, describe
from phase3_regime import classify

def build(root, first, last):
    analysis=describe(load(root,first,last))
    regime=classify(analysis)
    return dict(schema=1,mode='descriptive_only',
        generated_at_utc=datetime.now(timezone.utc).isoformat(),
        coverage=dict(first_utc=first,last_utc=last,
            assets=len(analysis['markets']),
            rows=len(analysis['markets'])*analysis['bars_per_asset']),
        regime=regime,markets=analysis['markets'],
        progress=dict(archive_reader='implemented',indicators='implemented',
            regime='implemented',report='implemented',
            simulation='not_authorized',app_integration='pending'),
        limitations=['Provisional regime thresholds','Descriptive historical data only',
            'No evidence of predictive performance'],
        strategy_execution=False,real_orders=False)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--root',type=Path,required=True)
    p.add_argument('--first',required=True)
    p.add_argument('--last',required=True)
    a=p.parse_args()
    print(json.dumps(build(a.root,a.first,a.last),indent=2,allow_nan=False))
