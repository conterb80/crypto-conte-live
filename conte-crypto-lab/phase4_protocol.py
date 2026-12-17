"""Frozen engineering protocol v1; synthetic rehearsal only, no historical replay."""
import hashlib
import json
from datetime import date, datetime, timedelta, timezone

from collector import audit, bounds
from engine import ASSETS, Bar, H, validate
from phase4_policy import synthetic_policy, targets_from_prefix
from phase4_sim import benchmarks, replay

# The dates are fixed rather than selected after seeing evaluation outcomes.
# Execution assumptions are frozen for this engineering version, not a strategy.
_PROTOCOL_JSON = """{
  "schema": 1,
  "version": "phase4-engineering-v1",
  "universe": ["AAVE","ADA","ARB","ATOM","AVAX","BTC","DOGE","DOT","ETH","FIL","INJ","LINK","LTC","NEAR","OP","RENDER","SOL","SUI","UNI","XRP"],
  "market": "USDT spot, hourly UTC",
  "first_utc": "2026-12-08",
  "development_end_utc": "2027-02-05",
  "evaluation_start_utc": "2027-02-06",
  "last_utc": "2027-03-07",
  "development_days": 60,
  "evaluation_days": 30,
  "initial": 150.0,
  "fee": 0.0025,
  "slippage": 0.001,
  "cost_multipliers": [1, 2],
  "max_positions": 1,
  "leverage": 1,
  "execution": "closed-hour decision, next-hour open; ignore final-bar target",
  "boundary": "independent cash resets, no signals or positions carried across segments",
  "benchmarks": "cash and BTC buy-and-hold from first eligible next-bar open",
  "valuation": "hourly close net of hypothetical liquidation costs; no forced sale",
  "turnover": "executed gross notional / initial capital",
  "policy": "synthetic BTC two-close fixture only; no historical hypothesis frozen",
  "historical_evaluation_enabled": false
}"""
def protocol():
    p=json.loads(_PROTOCOL_JSON)
    if tuple(p['universe'])!=ASSETS:
        raise ValueError('frozen universe changed')
    return p

def protocol_id():
    return hashlib.sha256(json.dumps(protocol(), sort_keys=True,
        separators=(',', ':'), allow_nan=False).encode()).hexdigest()

def _day_ms(day):
    return int(datetime.fromisoformat(day).replace(tzinfo=timezone.utc).timestamp()*1000)

def split(series):
    """Validate all 90 days and return disjoint, chronologically fixed segments."""
    p=protocol()
    times=validate(series)
    expected=list(range(_day_ms(p['first_utc']),
        _day_ms(p['last_utc'])+24*H,H))
    if times!=expected:
        raise ValueError('exact fixed 90-day hourly window required')
    n=24*p['development_days']
    if times[n]!=_day_ms(p['evaluation_start_utc']):
        raise ValueError('invalid evaluation boundary')
    return ({s:tuple(series[s][:n]) for s in ASSETS},
            {s:tuple(series[s][n:]) for s in ASSETS})

def coverage(root,last):
    """Read-only archive audit; future days are pending, not missing."""
    bounds(last)
    p=protocol()
    first=date.fromisoformat(p['first_utc'])
    end=date.fromisoformat(p['last_utc'])
    checked=min(end,date.fromisoformat(last))
    n=max(0,(checked-first).days+1)
    state=audit(root,p['first_utc'],checked.isoformat()) if n else dict(
        valid_days=0,missing=[],invalid=[],complete=True)
    ready=(n==90 and state['complete'] and state['valid_days']==90)
    return dict(schema=1,phase=4,protocol_id=protocol_id(),
        protocol_version=p['version'],development_authorized=True,
        first_utc=p['first_utc'],last_utc=p['last_utc'],as_of_closed_day_utc=last,
        required_days=90,valid_days=state['valid_days'],elapsed_days=n,
        pending_days=90-n,missing=state['missing'],invalid=state['invalid'],
        coverage_ready=ready,development_end_utc=p['development_end_utc'],
        evaluation_start_utc=p['evaluation_start_utc'],
        simulation_ready=False,simulation_executed=False,
        historical_evaluation_enabled=False,strategy_execution=False,real_orders=False,
        remaining_gates=['90 contiguous validated days']*(not ready)+[
            'freeze a separately versioned research hypothesis before historical evaluation'])

def _fixture():
    first=_day_ms(protocol()['first_utc'])
    # Deterministic oscillation with nonidentical assets, not market observations.
    result={}
    for j,s in enumerate(ASSETS):
        bars=[]
        for i in range(90*24):
            o=100+j+(i%17)
            c=o+(1 if i%3 else -1)
            bars.append(Bar(first+i*H,o,max(o,c),min(o,c),c,1.))
        result[s]=bars
    return result

def _segment(series,cost_multiplier):
    p=protocol()
    kwargs=dict(initial=p['initial'],fee=p['fee']*cost_multiplier,
        slip=p['slippage']*cost_multiplier)
    targets=targets_from_prefix(series,synthetic_policy)
    results=dict(policy=replay(series,targets,**kwargs),**benchmarks(series,**kwargs))
    return {key:{k:v for k,v in value.items() if k!='fills'}
        for key,value in results.items()}

def synthetic_report():
    """Only internally generated fixtures can enter this entry point."""
    development,evaluation=split(_fixture())
    return dict(schema=1,mode='synthetic_technical_only',protocol_id=protocol_id(),
        historical_evaluation=False,strategy_execution=False,real_orders=False,
        development={str(m):_segment(development,m) for m in protocol()['cost_multipliers']},
        evaluation={str(m):_segment(evaluation,m) for m in protocol()['cost_multipliers']})

if __name__=='__main__':
    print(json.dumps(synthetic_report(),indent=2,allow_nan=False))
