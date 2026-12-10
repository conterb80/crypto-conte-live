"""Verified monthly Binance Spot 1h archives; no exchange credentials."""
import argparse
import csv
import hashlib
import io
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile
from engine import ASSETS, Bar, H, validate

BASE = 'https://data.binance.vision/data/spot/monthly/klines'


def month_bounds(month):
    start = datetime.strptime(month, '%Y-%m').replace(tzinfo=timezone.utc)
    if start.strftime('%Y-%m') != month:
        raise ValueError('use YYYY-MM')
    end = start.replace(year=start.year+1, month=1) if start.month==12 else start.replace(month=start.month+1)
    return int(start.timestamp()*1000), int(end.timestamp()*1000)


def checksum(data, expected):
    digest = hashlib.sha256(data).hexdigest()
    if digest != expected.lower():
        raise ValueError('SHA256 mismatch')
    return digest


def parse_zip(data, symbol, month):
    start, end = month_bounds(month)
    name = f'{symbol}USDT-1h-{month}.csv'
    with ZipFile(io.BytesIO(data)) as archive:
        if archive.namelist() != [name]:
            raise ValueError('unexpected archive contents')
        with archive.open(name) as raw:
            rows = csv.reader(io.TextIOWrapper(raw, encoding='utf-8-sig'))
            bars = []
            for row in rows:
                if len(row) != 12:
                    raise ValueError('unexpected kline schema')
                t, close = int(row[0]), int(row[6])
                unit = 1000 if t >= 10**14 else 1
                if t % (H*unit) or close != t+H*unit-1:
                    raise ValueError('invalid candle timestamps')
                bars.append(Bar(t//unit, *map(float, row[1:6])))
    expected = list(range(start,end,H))
    if [b.t for b in bars] != expected:
        raise ValueError('incomplete month or duplicate timestamp')
    validate({'BTC': bars}, ('BTC',))
    return bars


def get(url):
    with urlopen(url, timeout=30) as response:
        return response.read(4_000_001)


def fetch_month(symbol, month, cache, get_bytes=get):
    if symbol not in ASSETS:
        raise ValueError('unknown symbol')
    _, end = month_bounds(month)
    if end > int(datetime.now(timezone.utc).timestamp()*1000):
        raise ValueError('month not closed')
    filename = f'{symbol}USDT-1h-{month}.zip'
    url = f'{BASE}/{symbol}USDT/1h/{filename}'
    cache = Path(cache); cache.mkdir(parents=True,exist_ok=True)
    target = cache/filename; sidecar = cache/(filename+'.CHECKSUM')
    if target.exists() and sidecar.exists():
        data, meta = target.read_bytes(), sidecar.read_bytes()
    else:
        data, meta = get_bytes(url), get_bytes(url+'.CHECKSUM')
    if len(data)>4_000_000 or len(meta)>1024:
        raise ValueError('oversize response')
    fields = meta.decode('ascii').split()
    if len(fields)!=2 or fields[1].lstrip('*')!=filename:
        raise ValueError('unexpected checksum metadata')
    digest = checksum(data, fields[0])
    bars = parse_zip(data,symbol,month)
    for path, content in ((target,data),(sidecar,meta)):
        tmp=path.with_suffix(path.suffix+'.tmp'); tmp.write_bytes(content); tmp.replace(path)
    return bars, {'symbol':symbol,'month':month,'hours':len(bars),'sha256':digest,'url':url}


def collect(months, cache, assets=ASSETS):
    if not months or any(month_bounds(a)[1]!=month_bounds(b)[0] for a,b in zip(months,months[1:])):
        raise ValueError('nonconsecutive months')
    data={s:[] for s in assets}; manifest=[]; errors=[]
    for month in months:
        for symbol in assets:
            try:
                bars, info=fetch_month(symbol,month,cache)
                data[symbol].extend(bars); manifest.append(info)
            except Exception as exc:
                errors.append({'symbol':symbol,'month':month,'error':str(exc)})
    report={'complete':not errors,'assets':list(assets),'months':months,'files':manifest,'errors':errors}
    if not errors:
        validate(data,assets)
    return (None if errors else data), report


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('months',nargs='+'); p.add_argument('--cache',required=True); p.add_argument('--manifest',required=True)
    a=p.parse_args(); data, report=collect(a.months,a.cache)
    dest=Path(a.manifest); dest.parent.mkdir(parents=True,exist_ok=True)
    tmp=dest.with_suffix(dest.suffix+'.tmp'); tmp.write_text(json.dumps(report,indent=2)+'\n'); tmp.replace(dest)
    print(f"Verified {len(report['files'])} monthly archives; {len(report['errors'])} errors")
    raise SystemExit(0 if data is not None else 1)
