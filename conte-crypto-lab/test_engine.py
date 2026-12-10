import unittest
from engine import Bar,H,validate,simulate,signal_map


def fixture(n=240):
    bars=[Bar(i*H,100,101,99,100,1) for i in range(n)]
    for i in range(176,180): bars[i]=Bar(i*H,102,105,102,104,1)
    bars[180]=Bar(180*H,104,115,90,104,1)
    return {'BTC':bars}

class Tests(unittest.TestCase):
    def test_gap(self):
        s=fixture(); del s['BTC'][3]
        with self.assertRaises(ValueError): validate(s,('BTC',))
    def test_bad_ohlc(self):
        s=fixture(); s['BTC'][0]=Bar(0,100,99,98,100,1)
        with self.assertRaises(ValueError): validate(s,('BTC',))
    def test_no_lookahead(self):
        b=fixture()['BTC']; full=signal_map(b,'M1'); short=signal_map(b[:180],'M1')
        self.assertIn(180*H,short); self.assertEqual(full[180*H],short[180*H]); self.assertNotIn(176*H,short)
    def test_ambiguous(self):
        r=simulate(fixture(),180*H,240*H,'M1',assets=('BTC',)); self.assertEqual(r['ambiguous'],1); self.assertLess(r['trades'][0]['pnl'],0); self.assertEqual(r['trades'][0]['entry_time'],180*H)
    def test_cash(self):
        r=simulate(fixture(),180*H,240*H,'CASH',assets=('BTC',)); self.assertEqual(r['equity'],150); self.assertEqual(r['closed'],0)
    def test_btc_cost(self):
        s=fixture(); r=simulate(s,180*H,240*H,'BTC',assets=('BTC',)); self.assertLess(r['equity'],150*100/104); self.assertEqual(r['closed'],0)
    def test_cost_stress(self):
        s=fixture(); a=simulate(s,180*H,240*H,'BTC',1,('BTC',)); b=simulate(s,180*H,240*H,'BTC',2,('BTC',)); self.assertLess(b['equity'],a['equity'])
    def test_m2_signal(self):
        b=[Bar(i*H,100,101,99,100,1) for i in range(176)]
        for i in range(168,172): b[i]=Bar(i*H,94,95,93,94,1)
        for i in range(172,176): b[i]=Bar(i*H,94,95,93,94,1)
        b.extend(Bar(i*H,96,98,96,97,1) for i in range(176,180))
        self.assertIn(180*H,signal_map(b,'M2'))
    def test_warmup(self):
        with self.assertRaises(ValueError): simulate(fixture(),4*H,240*H,'M1',assets=('BTC',))

if __name__=='__main__': unittest.main()
