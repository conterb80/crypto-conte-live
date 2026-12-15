"""Deterministic offline tests for phase 3; no network or orders."""
import unittest
from engine import ASSETS, Bar, H
from phase3_analysis import describe, load
from tempfile import TemporaryDirectory

def fixture():
    return {s:[Bar(i*H,100+i,100+i,100+i,100+i,10 if i<24 else 20) for i in range(48)] for s in ASSETS}

class Phase3Tests(unittest.TestCase):
    def test_metrics(self):
        r=describe(fixture())
        self.assertEqual(len(r['markets']),20)
        self.assertFalse(r['real_orders'])
        self.assertFalse(r['strategy_execution'])
        for m in r['markets'].values():
            self.assertAlmostEqual(m['return_24h_pct'],100*(147/123-1))
            self.assertAlmostEqual(m['relative_btc_24h_pp'],0)
            self.assertAlmostEqual(m['volume_change_pct'],100)
            self.assertEqual(m['volume_24h_base'],480)
    def test_gap(self):
        s=fixture();s['BTC'].pop(10)
        with self.assertRaises(ValueError): describe(s)
    def test_missing_market(self):
        s=fixture();del s['ETH']
        with self.assertRaises(ValueError): describe(s)
    def test_short(self):
        with self.assertRaises(ValueError): describe({s:b[:24] for s,b in fixture().items()})
    def test_zero_prior_volume(self):
        s=fixture()
        s['BTC']=[Bar(b.t,b.o,b.h,b.l,b.c,0 if i<24 else b.v) for i,b in enumerate(s['BTC'])]
        self.assertIsNone(describe(s)['markets']['BTC']['volume_change_pct'])
    def test_missing_archive(self):
        with TemporaryDirectory() as root:
            with self.assertRaises(ValueError): load(root,'2026-12-08','2026-12-08')

if __name__=='__main__': unittest.main()
