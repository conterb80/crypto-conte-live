"""One-off chronological historical validation replay. No trading and no strategy retuning."""
import argparse
import concurrent.futures
import json
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from engine import ASSETS, H, validate, simulate
from history import month_bounds, fetch_month
from report_metrics import metrics

COHORT=tuple(s for s in ASSETS if s!='RENDER')
MONTHS=['2025-12']+[f'2026-{m:02d}' for m in range(1,9)]
START=month_bounds('2026-01')[0]
END=month_bounds('2026-08')[1]

def acquire_one(symbol,month,cache):
    for attempt in range(3):
        try:
            return fetch_month(symbol,month,cache)
        except HTTPError as e:
            if e.code not in (429,500,502,503,504) or attempt==2: raise
        except (URLError,TimeoutError):
            if attempt==2: raise
        time.sleep(2**attempt)

def main(cache,out):
    out.mkdir(parents=True,exist_ok=True)
    data={s:[] for s in COHORT}; manifest=[]; errors=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        for month in MONTHS:
            tasks={s:pool.submit(acquire_one,s,month,cache) for s in COHORT}
            count=0
            for s,f in tasks.items():
                try:
                    bars,info=f.result()
                    data[s].extend(bars);manifest.append(info);count+=1
                except Exception as e:
                    errors.append(dict(symbol=s,month=month,error=str(e)))
            print(f'COVERAGE {month}: {count}/{len(COHORT)}',flush=True)
    coverage=dict(schema=1,cohort=list(COHORT),months=MONTHS,expected_files=len(COHORT)*len(MONTHS),verified_files=len(manifest),verified_rows=sum(x['hours'] for x in manifest),files=manifest,errors=errors,complete=not errors)
    (out/'coverage.json').write_text(json.dumps(coverage,indent=2)+'\n')
    print('COVERAGE_SUMMARY '+json.dumps({k:v for k,v in coverage.items() if k!='files'}),flush=True)
    if errors: raise SystemExit('Incomplete dataset: no simulation performed')
    validate(data,COHORT)
    hours=(END-START)//H
    results=[simulate(data,START,END,m,c,COHORT) for m in ('M1','M2','BTC','CASH') for c in (1,2)]
    report=dict(schema=1,stage='validation_2026_jan_aug',historical_only=True,virtual_only=True,protocol='v0.1',cohort=list(COHORT),start_ms=START,end_exclusive_ms=END,evaluation_hours=hours,warmup_month='2025-12',metrics=[metrics(r,hours) for r in results],results=results,limitations=['Fixed present-day survivor cohort; RENDER excluded before data retrieval because earlier history absent.','Chronologically separated retrospective validation, not prospective validation or guaranteed unseen data.','Stop-first ambiguity and hourly simulation; costs hypothetical.','No automatic promotion.'])
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print('METRICS '+json.dumps(report['metrics']),flush=True)
    print('PASS: Jan-Aug 2026 chronological replay completed',flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--cache',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();main(a.cache,a.out)
