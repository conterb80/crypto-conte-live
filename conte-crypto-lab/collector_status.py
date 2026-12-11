"""One iteration of data-quality collection; durable status, no trading."""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from collector import audit, collect_day

def run(root,first,last,max_days=3,collect=collect_day):
    if not 1<=max_days<=7: raise ValueError('bounded backfill required')
    initial=audit(root,first,last)
    actions=[];errors=[]
    if initial['invalid']:
        errors.append({'error':'existing archive invalid; manual diagnosis required'})
    else:
        for day in initial['missing'][:max_days]:
            try:
                action,doc=collect(root,day)
                actions.append({'date_utc':day,'action':action,'rows':doc['row_count'],'sha256':doc['sha256']})
            except Exception as exc:
                errors.append({'date_utc':day,'error':str(exc)})
    state=audit(root,first,last)
    state.update(checked_at_utc=datetime.now(timezone.utc).isoformat(),
        mode='data_quality_only',strategy_execution=False,real_orders=False,
        expected_rows=480*state['expected_days'],verified_rows=480*state['valid_days'],
        missing_before=initial['missing'],actions=actions,errors=errors,
        health='ok' if state['complete'] and not errors else 'degraded')
    return state

def write_status(path,status):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(status,indent=2,sort_keys=True)+'\n')
    tmp.replace(path)
    if json.loads(path.read_text())!=status: raise ValueError('status readback mismatch')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--root',type=Path,required=True);p.add_argument('--status',type=Path,required=True)
    p.add_argument('--first',required=True);p.add_argument('--last',required=True)
    p.add_argument('--max-days',type=int,default=3);a=p.parse_args()
    state=run(a.root,a.first,a.last,a.max_days)
    write_status(a.status,state)
    print('STATUS '+json.dumps(state),flush=True)
    raise SystemExit(0 if state['health']=='ok' else 1)
