import unittest
from engine import Bar,H,ASSETS
from phase4_sim import replay,benchmarks

def fixture(prices=(100,110,120,90)):
    return {s:[Bar(i*H,p,p,p,p,1) for i,p in enumerate(prices)] for s in ASSETS}

class SimulationTests(unittest.TestCase):
    def test_next_open(self):
        r=replay(fixture(),{0:'BTC',H:None},fee=0,slip=0)
        self.assertEqual([x['t'] for x in r['fills']],[H,2*H])
        self.assertAlmostEqual(r['equity'],150*120/110)
    def test_costs(self):
        r=replay(fixture((100,100,100)),{0:'BTC',H:None},fee=.01,slip=.02)
        self.assertAlmostEqual(r['equity'],150/1.01/1.02*.98*.99)
        self.assertGreater(r['drawdown'],0)
        self.assertGreater(r['turnover'],1)
    def test_future_changes_do_not_change_prior_fills(self):
        a=replay(fixture(),{0:'BTC',H:None})
        b=replay(fixture((100,110,120,999)),{0:'BTC',H:None})
        self.assertEqual(a['fills'],b['fills'])
    def test_last_signal_not_executed(self):
        self.assertEqual(replay(fixture(),{3*H:'BTC'})['fill_count'],0)
    def test_benchmarks(self):
        r=benchmarks(fixture(),fee=0,slip=0)
        self.assertEqual(r['cash']['equity'],150)
        self.assertAlmostEqual(r['btc']['equity'],150*90/110)
    def test_invalid(self):
        with self.assertRaises(ValueError): replay(fixture(),{0:'UNKNOWN'})
        with self.assertRaises(ValueError): replay(fixture(),{},fee=-1)
    def test_gap(self):
        s=fixture();s['BTC'].pop(1)
        with self.assertRaises(ValueError): replay(s,{})
    def test_no_real(self):
        self.assertFalse(replay(fixture(),{})['real_orders'])

if __name__=='__main__': unittest.main()
