import hashlib
import io
import tempfile
import unittest
from zipfile import ZipFile
from history import month_bounds, parse_zip, checksum, fetch_month
from engine import H


def archive(month, unit=1, drop=False, bad_close=False):
    start,end=month_bounds(month); lines=[]
    for t in range(start,end,H):
        if drop and t==start: continue
        lines.append(','.join(map(str,[t*unit,100,102,99,101,5,(t+H)*unit-1+int(bad_close),0,1,0,0,0])))
    mem=io.BytesIO()
    with ZipFile(mem,'w') as z: z.writestr(f'BTCUSDT-1h-{month}.csv','\n'.join(lines))
    return mem.getvalue()


class HistoryTests(unittest.TestCase):
    def test_milliseconds_leap(self):
        self.assertEqual(len(parse_zip(archive('2024-02'),'BTC','2024-02')),696)
    def test_microseconds(self):
        bars=parse_zip(archive('2025-01',1000),'BTC','2025-01')
        self.assertEqual(bars[0].t,month_bounds('2025-01')[0]); self.assertEqual(len(bars),744)
    def test_missing_hour(self):
        with self.assertRaises(ValueError): parse_zip(archive('2025-01',1000,drop=True),'BTC','2025-01')
    def test_invalid_close(self):
        with self.assertRaises(ValueError): parse_zip(archive('2025-01',1000,bad_close=True),'BTC','2025-01')
    def test_checksum(self):
        with self.assertRaises(ValueError): checksum(b'bad','0'*64)
    def test_cache(self):
        data=archive('2024-02'); meta=(hashlib.sha256(data).hexdigest()+'  BTCUSDT-1h-2024-02.zip\n').encode()
        with tempfile.TemporaryDirectory() as d:
            a,_=fetch_month('BTC','2024-02',d,lambda u:meta if u.endswith('.CHECKSUM') else data)
            b,_=fetch_month('BTC','2024-02',d,lambda u:self.fail('unexpected network request'))
            self.assertEqual(a,b)

if __name__=='__main__': unittest.main()
