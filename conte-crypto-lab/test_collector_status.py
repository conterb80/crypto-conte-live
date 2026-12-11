import tempfile
import unittest
from pathlib import Path
from collector import collect_day
from collector_status import run, write_status
from test_collector import rows

class StatusTests(unittest.TestCase):
    def test_partial_failure_then_recovery(self):
        with tempfile.TemporaryDirectory() as d:
            def fault(root,day):
                if day=='2026-11-20': raise TimeoutError('synthetic')
                return collect_day(root,day,rows)
            a=run(d,'2026-11-20','2026-11-21',collect=fault)
            self.assertEqual(a['health'],'degraded')
            self.assertEqual(a['verified_rows'],480)
            self.assertEqual(a['missing'],['2026-11-20'])
            b=run(d,'2026-11-20','2026-11-21',collect=lambda root,day:collect_day(root,day,rows))
            self.assertEqual(b['health'],'ok')
            self.assertEqual(b['verified_rows'],960)
            write_status(Path(d)/'status.json',b)
    def test_bounded_recovery(self):
        with tempfile.TemporaryDirectory() as d:
            a=run(d,'2026-11-20','2026-11-22',1,lambda root,day:collect_day(root,day,rows))
            self.assertEqual(a['valid_days'],1)
            self.assertEqual(len(a['missing']),2)
            self.assertEqual(a['health'],'degraded')
    def test_corruption_stops_backfill(self):
        with tempfile.TemporaryDirectory() as d:
            collect_day(d,'2026-11-20',rows)
            (Path(d)/'2026-11-20.json').write_text('{}')
            a=run(d,'2026-11-20','2026-11-21',collect=lambda *a:self.fail('unexpected fetch'))
            self.assertEqual(a['health'],'degraded')
            self.assertEqual(len(a['invalid']),1)

if __name__=='__main__':unittest.main()
