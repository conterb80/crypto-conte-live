"""Read the persisted connector sample; no trading or network access."""
import argparse
import json
from datetime import datetime
from pathlib import Path
from engine import ASSETS, Bar, H, validate, simulate

def millis(s):
    d=datetime.fromisoformat(s.replace('Z','+00:00'))
    if d.utcoffset() is None or d.utcoffset().total_seconds()!=0:
        raise ValueError('UTC required')
    return int(d.timestamp()*1000)

def load(paths):
    series={}; bounds=None
    for p in paths:
        j=json.loads(Path(p).read_text())
        if j.get('schema')!=1 or j.get('interval')!='1h' or j.get('source')!='Binance spot klines via connector':
            raise ValueError('unexpected sample metadata')
        current=(millis(j['fromUTC']),millis(j['toExclusiveUTC']))
        if bounds is None: bounds=current
        if current!=bounds or current[1]<=current[0] or any(t%H for t in current):
            raise ValueError('inconsistent interval')
        for s,rows in j['markets'].items():
            if s in series: raise ValueError('duplicate market '+s)
            if len(rows)!=(current[1]-current[0])//H: raise ValueError('incomplete market '+s)
            bars=[]
            for i,r in enumerate(rows):
                if len(r)!=7 or r[0]!=current[0]+i*H or r[6]!=r[0]+H-1:
                    raise ValueError('invalid timestamps '+s)
                bars.append(Bar(r[0],*map(float,r[1:6])))
            series[s]=bars
    validate(series)
    return series,bounds

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('paths',nargs='+')
    a=p.parse_args()
    s,(first,end)=load(a.paths)
    start=first+176*H
    results=[simulate(s,start,end,method,cost) for method in ('M1','M2','BTC','CASH') for cost in (1,2)]
    print(json.dumps({'diagnostic_only':True,'evaluation_hours':(end-start)//H,'rows':sum(map(len,s.values())),'results':results},indent=2))
