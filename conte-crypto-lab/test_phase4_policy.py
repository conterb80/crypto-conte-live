import unittest
from engine import H
from test_phase4_sim import fixture
from phase4_policy import audit_prefix, synthetic_policy, synthetic_replay, targets_from_prefix

class PolicyTests(unittest.TestCase):
    def test_prefix(self):
        self.assertEqual(audit_prefix(fixture(),synthetic_policy),{0:None,H:'BTC',2*H:'BTC',3*H:None})
    def test_future_perturbation(self):
        a=fixture(); b=fixture((100,110,120,999))
        self.assertEqual(list(audit_prefix(a,synthetic_policy).items())[:3],list(audit_prefix(b,synthetic_policy).items())[:3])
        self.assertEqual(synthetic_replay(a)['fills'],synthetic_replay(b)['fills'])
    def test_next_open(self):
        r=synthetic_replay(fixture(),fee=0,slip=0)
        self.assertEqual(r['fills'][0]['t'],2*H)
        self.assertAlmostEqual(r['equity'],150*90/120)
    def test_invalid_target(self):
        with self.assertRaises(ValueError): targets_from_prefix(fixture(),lambda p:'UNKNOWN')
    def test_stateful_policy_rejected(self):
        counter=[0]
        def policy(p):
            counter[0]+=1
            return 'BTC' if counter[0]==1 else None
        with self.assertRaises(ValueError): audit_prefix(fixture(),policy)

# The existing phase4 CI invokes this module explicitly.
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from datetime import date, datetime, timedelta, timezone
from engine import Bar, ASSETS
from phase4_protocol import protocol, protocol_id, split, coverage, synthetic_report, _fixture, _segment

class ProtocolTests(unittest.TestCase):
    def test_protocol_frozen(self):
        self.assertEqual(protocol_id(),'3201234e952f8cd949c138a35a360113a2e26d1105c452d6c5fa84c511b2d65a')
        self.assertEqual(tuple(protocol()['universe']),ASSETS)
        self.assertFalse(protocol()['historical_evaluation_enabled'])
    def test_exact_split(self):
        a,b=split(_fixture())
        self.assertEqual((len(a['BTC']),len(b['BTC'])),(1440,720))
        self.assertEqual(a['BTC'][-1].t+H,b['BTC'][0].t)
        self.assertEqual(datetime.fromtimestamp(b['BTC'][0].t/1000,timezone.utc).date(),date(2027,2,6))
    def test_reject_short_and_shifted(self):
        series=_fixture()
        with self.assertRaises(ValueError): split({s:v[:-1] for s,v in series.items()})
        shifted={s:[Bar(b.t+H,b.o,b.h,b.l,b.c,b.v) for b in bars] for s,bars in series.items()}
        with self.assertRaises(ValueError): split(shifted)
    def test_evaluation_change_cannot_affect_development(self):
        series=_fixture()
        a,_=split(series)
        original=_segment(a,1)
        for i in range(1440,2160):
            b=series['BTC'][i]
            series['BTC'][i]=Bar(b.t,2*b.o,2*b.h,2*b.l,2*b.c,b.v)
        changed,_=split(series)
        self.assertEqual(original,_segment(changed,1))
    def test_no_boundary_signal_carry(self):
        _,b=split(_fixture())
        targets=targets_from_prefix(b,synthetic_policy)
        self.assertIsNone(targets[b['BTC'][0].t])
        from phase4_sim import replay
        r=replay(b,targets)
        self.assertTrue(all(f['t']>=b['BTC'][0].t+2*H for f in r['fills']))
    def test_synthetic_costs_and_benchmarks(self):
        r=synthetic_report()
        self.assertFalse(r['historical_evaluation'])
        self.assertFalse(r['real_orders'])
        for name,hours in (('development',1440),('evaluation',720)):
            base,stress=r[name]['1'],r[name]['2']
            for v in (base,stress):
                self.assertEqual(v['cash']['equity'],150.)
                self.assertEqual(v['btc']['fill_count'],1)
                for k in ('policy','cash','btc'):
                    self.assertEqual(v[k]['hours'],hours)
                    self.assertGreaterEqual(v[k]['equity'],0.)
                    self.assertGreaterEqual(v[k]['turnover'],0.)
                    self.assertTrue(0<=v[k]['drawdown']<=1)
            self.assertLess(stress['policy']['equity'],base['policy']['equity'])
            self.assertLess(stress['btc']['equity'],base['btc']['equity'])
    def test_pending_days_not_reported_missing(self):
        with TemporaryDirectory() as root:
            r=coverage(Path(root),'2026-12-16')
        self.assertEqual(r['elapsed_days'],9)
        self.assertEqual(r['pending_days'],81)
        self.assertEqual(len(r['missing']),9)
        self.assertFalse(r['coverage_ready'])
        self.assertFalse(r['simulation_ready'])
    def test_full_coverage_does_not_authorize_historical_replay(self):
        # Mock wall clock and audit, not market data. Even full coverage is not permission.
        with patch('phase4_protocol.bounds'),patch('phase4_protocol.audit',return_value=dict(
                valid_days=90,missing=[],invalid=[],complete=True)):
            r=coverage(Path('/unused'),'2027-03-07')
        self.assertTrue(r['coverage_ready'])
        self.assertFalse(r['simulation_ready'])
        self.assertFalse(r['historical_evaluation_enabled'])
    def test_open_day_rejected(self):
        today=datetime.now(timezone.utc).date().isoformat()
        with self.assertRaises(ValueError): coverage(Path('/unused'),today)

from phase4_hypothesis import (hypothesis, hypothesis_id, research_targets,
    synthetic_report as hypothesis_report, _assessment, _fixture as hypothesis_fixture)
from phase4_gate import readiness as research_readiness
from phase4_sim import replay
import copy

def breadth_fixture(positive, hours=241):
    return {s:[Bar(i*H,100.,101.,99.,100.+(
        1 if s in positive else 0)*int(i>=168),1.) for i in range(hours)]
        for s in ASSETS}

def fake_assessment_metrics():
    return {str(m):dict(candidate=dict(net_return=.04,drawdown=.04,
            turnover=6.,completed_round_trips=3),
        cash=dict(net_return=0.,drawdown=0.,turnover=0.),
        btc=dict(net_return=.08,drawdown=.10,turnover=1.))
        for m in (1,2)}

class HypothesisTests(unittest.TestCase):
    def test_registered_digest(self):
        self.assertEqual(hypothesis_id(),'c5cadc8b90f3944411cbd7552aea64c6c066b38179302c3c0dc13955b6f6e63b')
        self.assertEqual(hypothesis()["engineering_protocol_sha256"],protocol_id())
        self.assertFalse(hypothesis()["historical_evaluation_enabled"])
        with patch("phase4_hypothesis._SPEC","{}"):
            with self.assertRaises((KeyError,ValueError)): hypothesis()
    def test_exact_breadth_threshold(self):
        p={"BTC"}|set(s for s in ASSETS if s!="BTC" and s!="ETH")
        fourteen={"BTC"}|set(sorted(p-{"BTC"})[:13])
        thirteen={"BTC"}|set(sorted(fourteen-{"BTC"})[:12])
        self.assertEqual(research_targets(breadth_fixture(fourteen))[191*H],"BTC")
        self.assertIsNone(research_targets(breadth_fixture(thirteen))[191*H])
    def test_btc_must_be_positive(self):
        self.assertIsNone(research_targets(breadth_fixture(set(ASSETS)-{"BTC"}))[191*H])
    def test_daily_review_and_warmup(self):
        series=breadth_fixture(set(ASSETS))
        targets=research_targets(series)
        self.assertEqual(list(targets),[191*H,215*H,239*H])
        self.assertEqual(set(targets.values()),{"BTC"})
        fills=replay(series,targets)["fills"]
        self.assertEqual(len(fills),1)
        self.assertEqual(fills[0]["t"],192*H)
    def test_short_fixture_never_allocates(self):
        self.assertEqual(research_targets(breadth_fixture(set(ASSETS),191)),{})
    def test_missing_candle_rejected(self):
        series=breadth_fixture(set(ASSETS))
        series["BTC"].pop(200)
        with self.assertRaises(ValueError): research_targets(series)
    def test_future_suffix_does_not_change_prefix(self):
        series=breadth_fixture(set(ASSETS),300)
        changed=copy.deepcopy(series)
        for i in range(250,300):
            changed["BTC"][i]=Bar(i*H,70.,70.,70.,70.,1.)
        initial=research_targets(series)
        alternate=research_targets(changed)
        truncated=research_targets({s:v[:250] for s,v in series.items()})
        self.assertEqual({t:v for t,v in initial.items() if t<250*H},truncated)
        self.assertEqual({t:v for t,v in alternate.items() if t<250*H},truncated)
        self.assertEqual([x for x in replay(series,initial)["fills"] if x["t"]<250*H],
            [x for x in replay(changed,alternate)["fills"] if x["t"]<250*H])
    def test_exit_next_bar_after_failed_review(self):
        series=breadth_fixture(set(ASSETS),250)
        for s in ASSETS:
            for i in range(200,250):
                series[s][i]=Bar(i*H,99.,99.,99.,99.,1.)
        r=replay(series,research_targets(series))
        self.assertEqual([(x["t"],x["side"]) for x in r["fills"]],
            [(192*H,"buy"),(216*H,"sell")])
    def test_holdout_has_independent_warmup(self):
        _,holdout=split(hypothesis_fixture())
        targets=research_targets(holdout)
        self.assertEqual(min(targets),holdout["BTC"][191].t)
        self.assertFalse(any(t<holdout["BTC"][191].t for t in targets))
    def test_synthetic_rehearsal_both_costs(self):
        r=hypothesis_report()
        self.assertEqual(r["mode"],"synthetic_technical_only")
        self.assertFalse(r["historical_evaluation"] or r["promotion_allowed"] or r["real_orders"])
        for name,hours in (("development",1440),("evaluation",720)):
            a,b=r[name]["1"],r[name]["2"]
            self.assertEqual(a["candidate"]["hours"],hours)
            self.assertEqual(a["cash"]["equity"],150.)
            self.assertEqual(a["btc"]["fill_count"],1)
            self.assertGreater(a["candidate"]["fill_count"],0)
            self.assertLess(b["candidate"]["equity"],a["candidate"]["equity"])
            self.assertEqual(a["candidate"]["completed_round_trips"],b["candidate"]["completed_round_trips"])
    def test_preliminary_criteria_never_promote(self):
        r=_assessment(fake_assessment_metrics())
        self.assertEqual(r["result"],"preliminary_criteria_met")
        self.assertFalse(r["promotion_allowed"] or r["real_orders"])
    def test_insufficient_round_trips(self):
        data=fake_assessment_metrics()
        data["1"]["candidate"]["completed_round_trips"]=2
        self.assertEqual(_assessment(data)["result"],"insufficient_sample")
    def test_stress_can_reject(self):
        data=fake_assessment_metrics()
        data["2"]["candidate"]["drawdown"]=.09
        self.assertEqual(_assessment(data)["result"],"criteria_not_met")
        self.assertIn("2:drawdown_limit",_assessment(data)["violations"])
    def test_no_return_capture_and_equal_drawdown_reject(self):
        data=fake_assessment_metrics()
        data["1"]["candidate"]["net_return"]=.039
        data["2"]["candidate"]["drawdown"]=data["2"]["btc"]["drawdown"]=.04
        violations=_assessment(data)["violations"]
        self.assertIn("1:insufficient_btc_return_capture",violations)
        self.assertIn("2:not_lower_drawdown_than_btc",violations)
    def test_turnover_and_cash_rejections(self):
        data=fake_assessment_metrics()
        data["1"]["candidate"]["turnover"]=12.01
        data["2"]["candidate"]["net_return"]=0.
        v=_assessment(data)["violations"]
        self.assertIn("1:turnover_limit",v)
        self.assertIn("2:not_positive_vs_cash",v)
    def test_missing_or_nonfinite_metrics_fail_closed(self):
        data=fake_assessment_metrics()
        del data["2"]
        with self.assertRaises(ValueError): _assessment(data)
        data=fake_assessment_metrics()
        data["2"]["candidate"]["net_return"]=float("nan")
        with self.assertRaises(ValueError): _assessment(data)
    def test_readiness_registered_but_still_no_historical_execution(self):
        with patch("phase4_protocol.bounds"),patch("phase4_protocol.audit",return_value=dict(
                valid_days=90,missing=[],invalid=[],complete=True)):
            state=research_readiness(Path("/unused"),"2027-03-07")
        self.assertTrue(state["coverage_ready"] and state["hypothesis_registered"])
        self.assertFalse(state["historical_evaluator_enabled"] or state["simulation_ready"])
        self.assertFalse(state["historical_evaluation_enabled"] or state["real_orders"])

if __name__=='__main__': unittest.main()
