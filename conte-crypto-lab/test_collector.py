import json
import tempfile
import unittest
from pathlib import Path
from collector import ASSETS, H, bounds, collect_day, audit, read, digest

DAY='2026-11-20'
def rows(symbol,start,end):
    return [[start+i*H,'100','101','99','100','1',start+(i+1)*H-1] for i in range(24)]

class CollectorTests(unittest.TestCase):
    def test_create_and_read(self):
        with tempfile.TemporaryDirectory() as d:
            action,doc=collect_day(d,DAY,rows)
            self.assertEqual(action,'created')
            self.assertEqual(doc['row_count'],480)
            self.assertEqual(read(Path(d)/(DAY+'.json'),DAY),doc)
    def test_duplicate_run_no_fetch(self):
        with tempfile.TemporaryDirectory() as d:
            collect_day(d,DAY,rows)
            p=Path(d)/(DAY+'.json');before=p.read_bytes()
            action,_=collect_day(d,DAY,lambda *a:self.fail('unexpected fetch'))
            self.assertEqual(action,'existing');self.assertEqual(p.read_bytes(),before)
    def test_missing_candle_never_publishes(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                collect_day(d,DAY,lambda *a:rows(*a)[:-1])
            self.assertFalse((Path(d)/(DAY+'.json')).exists())
    def test_duplicate_candle(self):
        def bad(*a):
            r=rows(*a);r[1]=r[0];return r
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):collect_day(d,DAY,bad)
    def test_corruption_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            collect_day(d,DAY,rows)
            p=Path(d)/(DAY+'.json');j=json.loads(p.read_text());j['markets']['BTC'][0][4]='99';p.write_text(json.dumps(j))
            before=p.read_bytes()
            with self.assertRaises(ValueError):collect_day(d,DAY,rows)
            self.assertEqual(p.read_bytes(),before)
            self.assertEqual(len(audit(d,DAY,DAY)['invalid']),1)
    def test_network_failure(self):
        def bad(*a):raise TimeoutError('synthetic timeout')
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(TimeoutError):collect_day(d,DAY,bad)
            self.assertEqual(audit(d,DAY,DAY)['missing'],[DAY])
    def test_backfill(self):
        with tempfile.TemporaryDirectory() as d:
            collect_day(d,'2026-11-21',rows)
            self.assertEqual(audit(d,DAY,'2026-11-21')['missing'],[DAY])
            collect_day(d,DAY,rows)
            self.assertTrue(audit(d,DAY,'2026-11-21')['complete'])
    def test_unclosed_day(self):
        with self.assertRaises(ValueError):bounds('2099-01-01')

if __name__=='__main__':unittest.main()
