"""Pre-registered H1 research hypothesis; only a synthetic entry point is enabled.

One frozen candidate, no parameter search, no historical loader or live execution.
The original engineering protocol and its dates are intentionally not modified.
"""
import hashlib
import json
import math

from engine import ASSETS, Bar, H, validate
from phase4_protocol import protocol, protocol_id, split
from phase4_sim import benchmarks, replay

_SPEC = """{
  "schema": 1,
  "id": "H1-breadth-filter-v1",
  "engineering_protocol_sha256": "3201234e952f8cd949c138a35a360113a2e26d1105c452d6c5fa84c511b2d65a",
  "review_closed_hour_utc": 23,
  "lookback_hours": 168,
  "minimum_positive_markets": 14,
  "require_positive_btc": true,
  "eligible_asset": "BTC",
  "otherwise": "cash",
  "hold_between_reviews": true,
  "zero_return_is_positive": false,
  "minimum_completed_round_trips": 3,
  "maximum_drawdown": 0.08,
  "minimum_fraction_of_positive_btc_return": 0.5,
  "maximum_turnover": 12.0,
  "positive_net_return_required": true,
  "strictly_lower_drawdown_than_btc": true,
  "criteria_apply_at_both_cost_levels": true,
  "historical_evaluation_enabled": false
}"""
_FROZEN_SHA256 = "c5cadc8b90f3944411cbd7552aea64c6c066b38179302c3c0dc13955b6f6e63b"

def hypothesis():
    spec = json.loads(_SPEC)
    if spec["engineering_protocol_sha256"] != protocol_id():
        raise ValueError("engineering protocol mismatch")
    digest = hashlib.sha256(json.dumps(spec, sort_keys=True,
        separators=(",", ":"), allow_nan=False).encode()).hexdigest()
    if digest != _FROZEN_SHA256:
        raise ValueError("frozen hypothesis changed")
    return spec

def hypothesis_id():
    hypothesis()
    return _FROZEN_SHA256

def research_targets(series):
    """Emit a target only at an eligible UTC close. Missing key means hold.

    The hypothesis compares each close with the close 168 hours earlier.
    There are no intra-day signals, no intrabar assumptions, and no warmup
    carried from another segment. Uses pure price comparisons, not a fit.
    """
    s = hypothesis()
    times = validate(series)
    n = s["lookback_hours"]
    targets = {}
    for i, t in enumerate(times):
        if i < n or (t // H) % 24 != s["review_closed_hour_utc"]:
            continue
        positive = {asset for asset in ASSETS
            if series[asset][i].c > series[asset][i-n].c}
        targets[t] = s["eligible_asset"] if (
            len(positive) >= s["minimum_positive_markets"] and "BTC" in positive
        ) else None
    return targets

def _metrics(result):
    return {**{k: v for k, v in result.items() if k != "fills"},
        "completed_round_trips": sum(f["side"] == "sell" for f in result["fills"])}

def _segment(series):
    p = protocol()
    targets = research_targets(series)
    out = {}
    for multiplier in p["cost_multipliers"]:
        kwargs = dict(initial=p["initial"], fee=p["fee"]*multiplier,
            slip=p["slippage"]*multiplier)
        results = dict(candidate=replay(series, targets, **kwargs),
            **benchmarks(series, **kwargs))
        out[str(multiplier)] = {k: _metrics(v) for k,v in results.items()}
    return out

def _assessment(results):
    """Preliminary criteria, NOT a certification. Called only on fixtures here."""
    spec = hypothesis()
    if set(results) != {str(x) for x in protocol()["cost_multipliers"]}:
        raise ValueError("both pre-registered cost levels required")
    violations, insufficient = [], []
    for key in ("1", "2"):
        r = results[key]
        candidate, btc, cash = (r[x] for x in ("candidate", "btc", "cash"))
        for metrics in (candidate, btc, cash):
            for field in ("net_return", "drawdown", "turnover"):
                if not math.isfinite(metrics[field]):
                    raise ValueError("nonfinite metric")
            if not (0 <= metrics["drawdown"] <= 1 and metrics["turnover"] >= 0):
                raise ValueError("invalid risk metrics")
        completed = candidate["completed_round_trips"]
        if type(completed) is not int or completed < 0:
            raise ValueError("invalid completed round trips")
        if candidate["net_return"] <= cash["net_return"] or candidate["net_return"] <= 0:
            violations.append(key+":not_positive_vs_cash")
        if candidate["drawdown"] > spec["maximum_drawdown"]:
            violations.append(key+":drawdown_limit")
        if candidate["drawdown"] >= btc["drawdown"]:
            violations.append(key+":not_lower_drawdown_than_btc")
        if candidate["net_return"] < spec["minimum_fraction_of_positive_btc_return"]*max(0., btc["net_return"]):
            violations.append(key+":insufficient_btc_return_capture")
        if candidate["turnover"] > spec["maximum_turnover"]:
            violations.append(key+":turnover_limit")
        if completed < spec["minimum_completed_round_trips"]:
            insufficient.append(key+":too_few_round_trips")
    state = "criteria_not_met" if violations else (
        "insufficient_sample" if insufficient else "preliminary_criteria_met")
    return dict(result=state, violations=violations, sample_flags=insufficient,
        promotion_allowed=False, real_orders=False)

def _fixture():
    """Deterministic invented trends across 20 symbols; never exchange data."""
    from phase4_protocol import _day_ms
    start = _day_ms(protocol()["first_utc"])
    result = {}
    for j, asset in enumerate(ASSETS):
        bars, close = [], 100.0+j
        for i in range(90*24):
            # Alternating 12-day positive/negative blocks. Not calibrated to markets.
            positive = (i // (12*24)) % 2 == 0
            move = (1.0 if positive else -1.0) * (0.02+j*0.0005)
            o = close
            close += move
            bars.append(Bar(start+i*H, o, max(o,close), min(o,close), close, 1.))
        result[asset] = bars
    return result

def synthetic_report():
    """No series or path argument: internally generated technical rehearsal."""
    dev, holdout = split(_fixture())
    development, evaluation = _segment(dev), _segment(holdout)
    return dict(schema=1, mode="synthetic_technical_only", hypothesis_id=hypothesis_id(),
        historical_evaluation=False, strategy_execution=False, real_orders=False,
        development=development, evaluation=evaluation,
        synthetic_assessment=_assessment(evaluation),
        promotion_allowed=False)

if __name__ == "__main__":
    print(json.dumps(synthetic_report(), indent=2, allow_nan=False))
