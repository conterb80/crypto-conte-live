"""Data-only daily collector. UTC closed bars, immutable validated archive."""
import argparse
import hashlib
import json
import math
import os
import tempfile
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen
from urllib.error import HTTPError, URLError
from engine import ASSETS, H, Bar, validate

ENDPOINT='https://data-api.binance.vision/api/v3/klines'
SOURCE='Binance public spot REST'
DAY=24*H

def bounds(day):
    d=date.fromisoformat(day)
    if d.isoformat()!=day: raise ValueError('canonical ISO date required')
    start=int(datetime(d.year,d.month,d.day,tzinfo=timezone.utc).timestamp()*1000)
    if start+DAY>int(datetime.now(timezone.utc).timestamp()*1000):
        raise ValueError('day not closed')
    return start,start+DAY

def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()

def digest(markets):
    return hashlib.sha256(canonical(markets)).hexdigest()

def validate_archive(doc,day):
    start,end=bounds(day)
    if doc.get('schema')!=1 or doc.get('date_utc')!=day or doc.get('source')!=SOURCE or doc.get('interval')!='1h' or doc.get('from_ms')!=start or doc.get('to_exclusive_ms')!=end:
        raise ValueError('invalid archive metadata')
    markets=doc['markets']
    if set(markets)!=set(ASSETS) or doc.get('row_count')!=24*len(ASSETS) or doc.get('sha256')!=digest(markets):
        raise ValueError('invalid universe, count or digest')
    series={}
    for s,rows in markets.items():
        if len(rows)!=24: raise ValueError('missing rows: '+s)
        for i,r in enumerate(rows):
            if len(r)!=7 or type(r[0]) is not int or type(r[6]) is not int or r[0]!=start+i*H or r[6]!=r[0]+H-1:
                raise ValueError('invalid UTC candle: '+s)
            if not all(isinstance(v,str) and v.strip() for v in r[1:6]):
                raise ValueError('invalid numeric encoding')
        series[s]=[Bar(r[0],*map(float,r[1:6])) for r in rows]
    validate(series)
    return doc

def fetch(symbol,start,end):
    query=urlencode(dict(symbol=symbol+'USDT',interval='1h',startTime=start,endTime=end-1,limit=24))
    for attempt in range(3):
        try:
            with urlopen(ENDPOINT+'?'+query,timeout=20) as res:
                body=res.read(100001)
            if len(body)>100000: raise ValueError('oversize response')
            rows=json.loads(body)
            if not isinstance(rows,list) or any(not isinstance(r,list) or len(r)!=12 for r in rows):
                raise ValueError('unexpected Binance response schema')
            return [r[:7] for r in rows]
        except HTTPError as exc:
            if exc.code not in (429,500,502,503,504) or attempt==2: raise
            delay=exc.headers.get('Retry-After','')
            if delay.isdigit() and int(delay)>30: raise
            time.sleep(max(2**attempt,int(delay) if delay.isdigit() else 0))
        except (URLError,TimeoutError):
            if attempt==2: raise
            time.sleep(2**attempt)

def read(path,day):
    return validate_archive(json.loads(path.read_text()),day)

def collect_day(root,day,fetcher=fetch):
    start,end=bounds(day)
    root=Path(root); root.mkdir(parents=True,exist_ok=True)
    target=root/(day+'.json')
    if target.exists():
        doc=read(target,day)
        return 'existing',doc
    markets={s:fetcher(s,start,end) for s in ASSETS}
    doc=dict(schema=1,date_utc=day,source=SOURCE,interval='1h',from_ms=start,to_exclusive_ms=end,markets=markets,row_count=sum(map(len,markets.values())),sha256=digest(markets))
    validate_archive(doc,day)
    # Exclusive publication: never replace an existing verified or damaged file.
    fd,tmp=tempfile.mkstemp(prefix=day+'-',suffix='.tmp',dir=root)
    try:
        with os.fdopen(fd,'wb') as out:
            out.write(canonical(doc)+b'\n');out.flush();os.fsync(out.fileno())
        read(Path(tmp),day)
        try:
            os.link(tmp,target)
        except FileExistsError:
            existing=read(target,day)
            if existing!=doc: raise ValueError('concurrent archive conflict')
            return 'existing',existing
        if read(target,day)!=doc: raise ValueError('readback mismatch')
    finally:
        Path(tmp).unlink(missing_ok=True)
    return 'created',doc

def audit(root,first,last):
    start,_=bounds(first);stop,_=bounds(last)
    if stop<start: raise ValueError('invalid date range')
    days=[];missing=[];invalid=[]
    d=date.fromisoformat(first);end=date.fromisoformat(last)
    while d<=end:
        key=d.isoformat();path=Path(root)/(key+'.json')
        if not path.exists(): missing.append(key)
        else:
            try: days.append({'date_utc':key,'sha256':read(path,key)['sha256'],'rows':480})
            except Exception as exc: invalid.append({'date_utc':key,'error':str(exc)})
        d+=timedelta(days=1)
    return dict(schema=1,first_utc=first,last_expected_utc=last,expected_days=(end-date.fromisoformat(first)).days+1,valid_days=len(days),latest_valid_day=days[-1]['date_utc'] if days else None,missing=missing,invalid=invalid,days=days,complete=not missing and not invalid)

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--first',required=True);p.add_argument('--last',required=True);p.add_argument('--max-days',type=int,default=3);a=p.parse_args()
    if not 1<=a.max_days<=7: raise ValueError('bounded backfill required')
    status=audit(a.root,a.first,a.last)
    if status['invalid']: raise SystemExit('Existing invalid archive; manual diagnosis required')
    errors=[]
    for day in status['missing'][:a.max_days]:
        try:
            action,doc=collect_day(a.root,day)
            print('COLLECT '+json.dumps(dict(day=day,action=action,rows=doc['row_count'],sha256=doc['sha256'])),flush=True)
        except Exception as exc:
            errors.append({'date_utc':day,'error':str(exc)})
            print('COLLECT_ERROR '+json.dumps(errors[-1]),flush=True)
    status=audit(a.root,a.first,a.last);status['errors']=errors
    status['checked_at_utc']=datetime.now(timezone.utc).isoformat()
    print('STATUS '+json.dumps(status),flush=True)
    if not status['complete']: raise SystemExit(1)

if __name__=='__main__':main()
