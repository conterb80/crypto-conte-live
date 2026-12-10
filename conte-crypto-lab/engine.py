"""CONTE CRYPTO LAB M1/M2 v0.1. Offline, virtual only. No exchange orders."""
import math
from dataclasses import dataclass

H = 3600000
ASSETS = tuple('AAVE ADA ARB ATOM AVAX BTC DOGE DOT ETH FIL INJ LINK LTC NEAR OP RENDER SOL SUI UNI XRP'.split())

@dataclass(frozen=True)
class Bar:
    t: int
    o: float
    h: float
    l: float
    c: float
    v: float


def validate(series, assets=ASSETS):
    if set(series) != set(assets) or 'BTC' not in series:
        raise ValueError('incomplete universe')
    times = [b.t for b in series['BTC']]
    if not times or any(t % H for t in times) or any(b-a != H for a,b in zip(times,times[1:])):
        raise ValueError('gap or timestamp error')
    for symbol, bars in series.items():
        if [b.t for b in bars] != times:
            raise ValueError('unaligned market: '+symbol)
        for b in bars:
            if not all(math.isfinite(x) for x in (b.o,b.h,b.l,b.c,b.v)) or min(b.o,b.h,b.l,b.c)<=0 or b.v<0 or b.h<max(b.o,b.l,b.c) or b.l>min(b.o,b.h,b.c):
                raise ValueError('invalid OHLCV: '+symbol)
    return times


def signal_map(bars, method):
    """Key is first hour after a closed 4h bar; never inspect a future bar."""
    out, q, block = {}, [], []
    for b in bars:
        if b.t % (4*H)==0:
            block=[]
        block.append(b)
        if len(block)!=4 or b.t%(4*H)!=3*H or block[0].t%(4*H):
            continue
        x=Bar(block[0].t,block[0].o,max(z.h for z in block),min(z.l for z in block),b.c,sum(z.v for z in block))
        if len(q)>=42:
            trs=[max(y.h-y.l,abs(y.h-z.c),abs(y.l-z.c)) for z,y in zip(q[-14:],q[-13:]+[x])]
            distance=max(2*sum(trs)/14,0.02*x.c)
            if method=='M1':
                hit=x.c>max(y.h for y in q[-42:])
            elif method=='M2':
                hit=q[-1].c<=0.95*q[-7].c and x.c>q[-1].h
            else:
                raise ValueError('unknown method')
            if hit:
                out[b.t+H]=(x.c,distance)
        q.append(x)
    return out


def simulate(series, start, end, method, cost_multiplier=1, assets=ASSETS):
    times=validate(series,assets)
    if method not in ('M1','M2','BTC','CASH') or cost_multiplier not in (1,2):
        raise ValueError('unknown experiment')
    if start%(4*H) or end%(4*H) or start<times[0]+176*H or end<=start or end>times[-1]+H:
        raise ValueError('invalid evaluation window or warmup')
    fee=.0025*cost_multiplier; slip=.001*cost_multiplier
    buy=lambda p:p*(1+slip)*(1+fee)
    sell=lambda p:p*(1-slip)*(1-fee)
    signals={s:signal_map(series[s],method) for s in assets} if method in ('M1','M2') else {}
    cash=150.; peak=150.; dd=0.; paused=False; positions={}; trades=[]; skipped=0; exposure=0; equity=150.
    def mark(prices):
        return cash+sum(p['qty']*sell(prices[s]) for s,p in positions.items())
    def risk_check(value):
        nonlocal peak,dd,paused
        peak=max(peak,value); dd=max(dd,1-value/peak)
        if dd>=.08 and method in ('M1','M2'): paused=True
    def close(s,t,raw,reason):
        nonlocal cash
        p=positions.pop(s); proceeds=p['qty']*sell(raw); cash+=proceeds
        trades.append(dict(symbol=s,entry_time=p['t'],exit_time=t,entry=p['entry'],exit=raw,reason=reason,pnl=proceeds-p['cost']))
    for i,t in enumerate(times):
        if t<start: continue
        if t>=end: break
        bars={s:series[s][i] for s in assets}; opens={s:b.o for s,b in bars.items()}
        risk_check(mark(opens))
        if method=='BTC' and t==start:
            qty=cash/buy(opens['BTC']); positions['BTC']=dict(qty=qty,t=t,entry=opens['BTC'],cost=cash); cash=0.
        if method in ('M1','M2'):
            # Exit gaps/expiry at open; entries cannot use this hour's high/low/close.
            for s,p in list(positions.items()):
                o=opens[s]
                if o<=p['stop']: close(s,t,o,'gap_stop')
                elif o>=p['target']: close(s,t,p['target'],'gap_target_conservative')
                elif t-p['t']>=72*H: close(s,t,o,'expiry')
            risk_check(mark(opens))
            for s in sorted(assets):
                sig=signals[s].get(t)
                if sig is None: continue
                if paused or s in positions or len(positions)>=2: skipped+=1; continue
                ref,d=sig; o=opens[s]; stop=ref-d; target=ref+2*d
                if not 0<stop<o<target: skipped+=1; continue
                loss=buy(o)-sell(stop)
                if loss<=0 or sell(target)<=buy(o): skipped+=1; continue
                eq=mark(opens); budget=min(.005*eq,max(0,.01*eq-sum(p['qty']*max(0,buy(p['entry'])-sell(p['stop'])) for p in positions.values())))
                qty=min(40/buy(o),cash/buy(o),budget/loss)
                cost=qty*buy(o)
                if cost<10: skipped+=1; continue
                positions[s]=dict(qty=qty,t=t,entry=o,cost=cost,stop=stop,target=target); cash-=cost
            if positions: exposure+=1
            for s,p in list(positions.items()):
                b=bars[s]; hit_stop=b.l<=p['stop']; hit_target=b.h>=p['target']
                if hit_stop: close(s,t+H,p['stop'],'ambiguous_stop_first' if hit_target else 'stop')
                elif hit_target: close(s,t+H,p['target'],'target')
        elif positions: exposure+=1
        equity=mark({s:b.c for s,b in bars.items()}); risk_check(equity)
    return dict(method=method,cost_multiplier=cost_multiplier,initial=150.,equity=equity,cash=cash,net=equity-150.,drawdown=dd,paused=paused,closed=len(trades),wins=sum(x['pnl']>0 for x in trades),ambiguous=sum(x['reason']=='ambiguous_stop_first' for x in trades),skipped=skipped,exposure_hours=exposure,open_positions=positions,trades=trades)
