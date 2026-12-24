"""Manual, guarded H1 offline evaluator. No network, portfolio or order access.

Only the frozen 90-day window is supported. Read-only preflight never runs
simulations; the evaluation requires explicit confirmation and a matching
dataset fingerprint obtained from a separate preflight on complete archives.
"""
import argparse
import hashlib
import json
from datetime import datetime, timedelta, timezone, date
from pathlib import Path

from collector import audit, read, canonical
from engine import ASSETS, Bar
from phase4_protocol import protocol, protocol_id, coverage, split
from phase4_hypothesis import hypothesis_id, _segment, _assessment

# Pin the exact implementation tested and registered before any holdout access.
_SOURCE_SHA256 = {
    "collector.py": "c022facbb3b1782a5be74702e57bfb12a0042c3d2be2146843acba6060ba1614",
    "engine.py": "5b676509bc409800501862be5c7f39196dcc14483651b44e577e4144be1880b4",
    "phase4_protocol.py": "ab776723696637f87240e1069e32912a934a4eba098c764e3c9d8956caa6eb65",
    "phase4_policy.py": "bfb679aaa204d4d981c5fc19a55b2ca47e3dc500269032f99974e3ae9b9af7e3",
    "phase4_sim.py": "4104db064490c6b25f861bebdac9590e24fce7f931b83b431e4ae6927e2d1172",
    "phase4_hypothesis.py": "394effdda4d8dc87af32d206b32ae0cc93a8755e6ff4a6b90d5f55d116adda5c",
}

def _sha(data):
    return hashlib.sha256(data).hexdigest()

def verified_sources():
    base = Path(__file__).resolve().parent
    for name, expected in _SOURCE_SHA256.items():
        if _sha((base/name).read_bytes()) != expected:
            raise ValueError("frozen implementation changed: "+name)
    return dict(_SOURCE_SHA256)

def _last_closed_day():
    return (datetime.now(timezone.utc).date()-timedelta(days=1)).isoformat()

def _snapshot(root):
    """Pin one in-memory verified snapshot, never re-read after simulation."""
    p = protocol()
    sources = verified_sources()
    if _last_closed_day() < p["last_utc"]:
        raise ValueError("90-day calendar window not closed")
    state = audit(root,p["first_utc"],p["last_utc"])
    expected = [(date.fromisoformat(p["first_utc"])+timedelta(days=i)).isoformat()
        for i in range(90)]
    if not (state["complete"] and state["valid_days"]==90
            and not state["missing"] and not state["invalid"]
            and [d["date_utc"] for d in state["days"]]==expected):
        raise ValueError("90 contiguous validated days required")
    series = {s:[] for s in ASSETS}
    manifest = []
    for item in state["days"]:
        day = item["date_utc"]
        doc = read(Path(root)/(day+".json"),day)
        if doc["sha256"] != item["sha256"] or doc["row_count"] != 480:
            raise ValueError("archive changed during audit: "+day)
        manifest.append(dict(date_utc=day, rows=480, markets_sha256=doc["sha256"],
            document_sha256=_sha(canonical(doc))))
        for s in ASSETS:
            series[s].extend(Bar(r[0],*map(float,r[1:6])) for r in doc["markets"][s])
    development, evaluation = split(series)
    binding = dict(schema=1, protocol_sha256=protocol_id(),
        hypothesis_sha256=hypothesis_id(), sources=sources,
        first_utc=p["first_utc"],last_utc=p["last_utc"],
        development_days=60,evaluation_days=30,markets=list(ASSETS),
        rows=43200,days=manifest)
    return binding, development, evaluation

def preflight(root):
    """Read-only readiness/provenance report; no targets, fills or metrics."""
    sources = verified_sources()
    state = coverage(root,_last_closed_day())
    state["remaining_gates"]=(["90 contiguous validated days"]
        if not state["coverage_ready"] else [])+["explicit manual offline confirmation"]
    result = dict(schema=1,mode="read_only_preflight",
        historical_evaluation=False,strategy_execution=False,real_orders=False,
        promotion_allowed=False,protocol_sha256=protocol_id(),
        hypothesis_sha256=hypothesis_id(),sources=sources,
        coverage=state,dataset_sha256=None,manual_evaluation_eligible=False)
    if state["coverage_ready"]:
        binding, _, _ = _snapshot(root)
        result["dataset_sha256"] = _sha(canonical(binding))
        result["manual_evaluation_eligible"] = True
        result["manifest"] = binding
    return result

def evaluate(root, *, expected_protocol, expected_hypothesis, expected_dataset,
             confirm_offline=False):
    """Explicit manual action, strictly after complete calendar and data gates."""
    if confirm_offline is not True:
        raise ValueError("explicit manual offline confirmation required")
    if expected_protocol != protocol_id() or expected_hypothesis != hypothesis_id():
        raise ValueError("frozen protocol or hypothesis acknowledgement mismatch")
    if not isinstance(expected_dataset,str) or len(expected_dataset)!=64 or any(
            x not in "0123456789abcdef" for x in expected_dataset):
        raise ValueError("complete preflight dataset SHA256 required")
    binding, development, evaluation = _snapshot(root)
    if _sha(canonical(binding)) != expected_dataset:
        raise ValueError("dataset changed since preflight")
    # Only now is the simulation kernel reached. No user-supplied policy,
    # date range, cost, parameter, or partial-window result is accepted.
    development_metrics = _segment(development)
    evaluation_metrics = _segment(evaluation)
    result = dict(schema=1,mode="historical_offline_research_only",
        historical_evaluation=True,strategy_execution=False,real_orders=False,
        promotion_allowed=False,protocol_sha256=expected_protocol,
        hypothesis_sha256=expected_hypothesis,dataset_sha256=expected_dataset,
        manifest=binding,development=development_metrics,evaluation=evaluation_metrics,
        assessment=_assessment(evaluation_metrics),
        limitations=["preliminary screening, not statistical validation",
            "fixed 30-day holdout, small correlated sample",
            "observed hourly drawdown is not an intrabar or guaranteed loss limit",
            "assumed execution costs and slippage, no real execution",
            "no parameter tuning or promotion"])
    result["report_sha256"]=_sha(canonical(result))
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,required=True,help="read-only daily archive")
    parser.add_argument("--evaluate",action="store_true",help="explicit manual offline evaluation")
    parser.add_argument("--expected-protocol-sha256")
    parser.add_argument("--expected-hypothesis-sha256")
    parser.add_argument("--expected-dataset-sha256")
    args=parser.parse_args()
    try:
        if args.evaluate:
            result=evaluate(args.root,expected_protocol=args.expected_protocol_sha256,
                expected_hypothesis=args.expected_hypothesis_sha256,
                expected_dataset=args.expected_dataset_sha256,confirm_offline=True)
        else:
            result=preflight(args.root)
        print(json.dumps(result,indent=2,allow_nan=False))
    except (ValueError,OSError) as exc:
        parser.exit(2,"BLOCKED: "+str(exc)+"\n")

if __name__=="__main__":
    main()
