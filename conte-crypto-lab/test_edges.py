import unittest
from unittest.mock import patch
from engine import Bar, H, simulate

ASSETS=('BTC','ETH','SOL')
START=180*H

def data(hours=100):
    return {s:[Bar(i*H,100,101,99,100,1) for i in range(180+hours)] for s in ASSETS}

def run(d,signals,method='M1',cost=1):
    with patch('engine.signal_map', side_effect=[signals.get(s,{}) for s in ASSETS]):
        return simulate(d,START,d['BTC'][-1].t+H,method,cost,ASSETS)

class EdgeTests(unittest.TestCase):
    def test_capacity_and_priority(self):
        r=run(data(4),{s:{START:(100,3)} for s in ASSETS})
        self.assertEqual(set(r['open_positions']),{'BTC','ETH'})
        self.assertEqual(r['skipped'],1)
        for p in r['open_positions'].values():
            self.assertLessEqual(p['cost'],40)
        self.assertGreaterEqual(r['cash'],0)
    def test_expiry(self):
        r=run(data(76),{'BTC':{START:(100,3)}})
        self.assertEqual(r['closed'],1)
        self.assertEqual(r['trades'][0]['reason'],'expiry')
        self.assertEqual(r['trades'][0]['exit_time'],START+72*H)
    def test_gap_stop(self):
        d=data(4);d['BTC'][181]=Bar(181*H,90,91,89,90,1)
        r=run(d,{'BTC':{START:(100,3)}})
        self.assertEqual(r['trades'][0]['reason'],'gap_stop')
        self.assertEqual(r['trades'][0]['exit'],90)
        self.assertLess(r['net'],-.75)
    def test_gap_target(self):
        d=data(4);d['BTC'][181]=Bar(181*H,110,111,109,110,1)
        r=run(d,{'BTC':{START:(100,3)}})
        self.assertEqual(r['trades'][0]['reason'],'gap_target_conservative')
        self.assertEqual(r['trades'][0]['exit'],106)
    def test_pause_no_new_entry(self):
        d=data(8)
        for s in ('BTC','ETH'): d[s][181]=Bar(181*H,50,51,49,50,1)
        r=run(d,{'BTC':{START:(100,2)},'ETH':{START:(100,2)},'SOL':{START+4*H:(100,2)}})
        self.assertTrue(r['paused']);self.assertGreaterEqual(r['drawdown'],.08)
        self.assertEqual(r['closed'],2);self.assertEqual(r['skipped'],1)
        self.assertFalse(r['open_positions'])
    def test_ledger_open_and_closed(self):
        d=data(4);d['BTC'][181]=Bar(181*H,100,101,95,96,1)
        r=run(d,{'BTC':{START:(100,3)},'ETH':{START:(100,3)}})
        self.assertEqual(r['closed'],1)
        p=r['open_positions']['ETH']; unreal=p['qty']*100*(1-.001)*(1-.0025)-p['cost']
        self.assertAlmostEqual(r['net'],sum(t['pnl'] for t in r['trades'])+unreal,places=10)
    def test_no_entry_outside_levels(self):
        d=data(4);d['BTC'][180]=Bar(180*H,107,108,106,107,1)
        r=run(d,{'BTC':{START:(100,3)}})
        self.assertEqual(r['skipped'],1);self.assertEqual(r['equity'],150)
    def test_no_funding_needed(self):
        r=run(data(4),{s:{START:(100,2)} for s in ASSETS},cost=2)
        self.assertGreaterEqual(r['cash'],0)
        self.assertLessEqual(len(r['open_positions']),2)
        for p in r['open_positions'].values(): self.assertLessEqual(p['cost'],40)

if __name__=='__main__':unittest.main()
