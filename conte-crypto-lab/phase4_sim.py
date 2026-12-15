"""Offline allocation kernel. Synthetic tests only until protocol and coverage gates pass."""
import math
from engine import H, validate, ASSETS

def replay(series, targets, fee=.0025, slip=.001, initial=150., assets=ASSETS):
    """targets maps closed-bar open timestamps to desired single asset or None.
    Missing target means hold. Decisions at t execute at t+H open.
    No callbacks receive future data. Final equity uses liquidation value.
    """
    times=validate(series,assets)
    if not all(math.isfinite(x) for x in (fee,slip,initial)) or not (0<=fee<1 and 0<=slip<1 and initial>0):
        raise ValueError('invalid costs or capital')
    if any(t not in times or s is not None and s not in assets for t,s in targets.items()):
        raise ValueError('invalid target')
    cash=initial; qty=0.; held=None; peak=initial; dd=0.; turnover=0.; fills=[]
    for i,t in enumerate(times):
        if t-H in targets and targets[t-H]!=held:
            if held is not None:
                raw=series[held][i].o
                gross=qty*raw*(1-slip)
                cash+=gross*(1-fee); turnover+=gross
                fills.append(dict(t=t,side='sell',symbol=held,gross=gross))
                qty=0.
            held=targets[t-H]
            if held is not None:
                raw=series[held][i].o
                gross=cash/(1+fee)
                qty=gross/(raw*(1+slip)); turnover+=gross
                fills.append(dict(t=t,side='buy',symbol=held,gross=gross))
                cash=0.
        equity=cash if held is None else cash+qty*series[held][i].c*(1-slip)*(1-fee)
        peak=max(peak,equity); dd=max(dd,1-equity/peak)
    return dict(initial=initial,equity=equity,net_return=equity/initial-1,
        drawdown=dd,turnover=turnover/initial,fill_count=len(fills),fills=fills,
        hours=len(times),fee=fee,slippage=slip,real_orders=False,
        mode='offline_kernel',drawdown_basis='hourly_close_liquidation',
        turnover_basis='executed_notional_over_initial')

def benchmarks(series, **kwargs):
    t=series['BTC'][0].t
    return dict(cash=replay(series,{},**kwargs),btc=replay(series,{t:'BTC'},**kwargs))
