"""Phase 4 readiness only. No trades, signals, network or archive writes."""
import argparse
import json
from datetime import date,timedelta
from pathlib import Path
from collector import audit

def readiness(root,last):
    end=date.fromisoformat(last)
    first=(end-timedelta(days=89)).isoformat()
    state=audit(root,first,last)
    return dict(schema=1,phase=4,development_authorized=True,
        first_utc=first,last_utc=last,required_days=90,
        valid_days=state['valid_days'],missing=state['missing'],
        invalid=state['invalid'],coverage_ready=state['complete'],
        development_end_utc=(end-timedelta(days=30)).isoformat(),
        evaluation_start_utc=(end-timedelta(days=29)).isoformat(),
        simulation_ready=False,simulation_executed=False,
        strategy_execution=False,real_orders=False,
        remaining_gates=['freeze experimental protocol','validate simulation engine'])

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--root',type=Path,required=True)
    p.add_argument('--last',required=True)
    a=p.parse_args()
    print(json.dumps(readiness(a.root,a.last),indent=2,allow_nan=False))
