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

if __name__=='__main__': unittest.main()
