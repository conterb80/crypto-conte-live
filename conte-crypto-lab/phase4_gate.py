"""Phase 4 fixed-window readiness only. No trades, signals, network or archive writes."""
import argparse
import json
from pathlib import Path
from phase4_protocol import coverage
from phase4_hypothesis import hypothesis, hypothesis_id

def readiness(root,last):
    state=coverage(root,last)
    spec=hypothesis()
    state.update(hypothesis_registered=True,hypothesis_name=spec["id"],
        hypothesis_sha256=hypothesis_id(),historical_evaluator_enabled=False)
    state["remaining_gates"]=(["90 contiguous validated days"]
        if not state["coverage_ready"] else [])+[
        "guarded historical evaluator not enabled; separate technical integration required"]
    return state

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--root',type=Path,required=True)
    p.add_argument('--last',required=True)
    a=p.parse_args()
    print(json.dumps(readiness(a.root,a.last),indent=2,allow_nan=False))
