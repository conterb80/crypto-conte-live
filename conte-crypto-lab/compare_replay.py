"""Compare Python replay with persisted JS report. Fail on any discrepancy."""
import json
import hashlib
import math
from pathlib import Path
from engine import H, simulate, signal_map
from sample_replay import load, millis

ROOT=Path(__file__).resolve().parent
def check(actual,expected,label):
    if isinstance(expected,(float,int)) and not isinstance(expected,bool):
        if not math.isclose(actual,expected,rel_tol=1e-10,abs_tol=1e-9):
            raise AssertionError(f'{label}: {actual} != {expected}')
    elif actual!=expected:
        raise AssertionError(f'{label}: {actual} != {expected}')

def main():
    report=json.loads((ROOT/'samples/audit-2026-11-20_30.json').read_text())
    paths=[]
    for source in report['source']:
        p=ROOT.parent/source['path']; raw=p.read_bytes()
        sha=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
        check(sha,source['sha'],str(p));paths.append(p)
    s,(first,end)=load(paths)
    start=first+176*H
    check(start,millis(report['fromUTC']),'start')
    check(end,millis(report['toExclusiveUTC']),'end')
    check(sum(map(len,s.values())),report['rows'],'rows')
    for method in ('M1','M2'):
        signals=[signal_map(b,method) for b in s.values()]
        check(sum(map(len,signals)),report['checks'][method]['all_signals'],method+' all signals')
        check(sum(start<=t<end for a in signals for t in a),report['checks'][method]['evaluation_signals'],method+' evaluated signals')
    keys=set()
    for ref in report['results']:
        method=ref['method']; cost=ref['cost_multiplier']
        if (method,cost) in keys: raise AssertionError('duplicate report scenario')
        keys.add((method,cost))
        r=simulate(s,start,end,method,cost)
        for k in ('equity','net','drawdown','closed','wins','skipped','exposure_hours'):
            check(r[k],ref[k],f'{method}/{cost}/{k}')
        check(len(r['open_positions']),ref['open'],method+' open')
        realized=sum(t['pnl'] for t in r['trades'])
        check(realized,ref['realized'],method+' realized')
        check(r['net']-realized,ref['unrealized'],method+' unrealized')
        for actual,expected in zip(r['trades'],ref['trades'],strict=True):
            for k,v in expected.items(): check(actual[k],v,method+' trade '+k)
        print(f'{method} costs x{cost}: equity {r["equity"]:.8f}, match')
    check(keys,{(m,c) for m in ('M1','M2','BTC','CASH') for c in (1,2)},'scenario coverage')
    print('PASS: Python/JS report agreement (8 scenarios); diagnostic only.')

if __name__=='__main__':main()
