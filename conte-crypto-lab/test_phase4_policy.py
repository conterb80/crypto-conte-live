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

if __name__=='__main__': unittest.main()
