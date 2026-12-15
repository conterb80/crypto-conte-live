import unittest
from phase3_regime import classify

def report(returns,vol=0.5):
    return dict(last_open_ms=0,markets={str(i):dict(return_24h_pct=r,hourly_log_volatility_24h_pct=vol) for i,r in enumerate(returns)})

class RegimeTests(unittest.TestCase):
    def test_bullish(self):
        self.assertEqual(classify(report([2]*7+[-2]*3))['direction'],'bullish')
    def test_bearish(self):
        self.assertEqual(classify(report([-2]*7+[2]*3))['direction'],'bearish')
    def test_sideways(self):
        self.assertEqual(classify(report([.2,-.2]))['direction'],'sideways')
    def test_mixed(self):
        self.assertEqual(classify(report([3,3,3,-2,-2]))['direction'],'mixed')
    def test_high_volatility(self):
        self.assertEqual(classify(report([0],1))['volatility_label'],'high')
    def test_invalid(self):
        with self.assertRaises(ValueError): classify(report([float('nan')]))
    def test_no_trading(self):
        r=classify(report([2]))
        self.assertFalse(r['real_orders'])
        self.assertFalse(r['strategy_execution'])

if __name__=='__main__': unittest.main()
