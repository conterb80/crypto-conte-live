"""Phase 4 fixed-window readiness only. No trades, signals, network or archive writes."""
import argparse
import json
from pathlib import Path
from phase4_protocol import coverage

def readiness(root,last):
    return coverage(root,last)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--root',type=Path,required=True)
    p.add_argument('--last',required=True)
    a=p.parse_args()
    print(json.dumps(readiness(a.root,a.last),indent=2,allow_nan=False))
