"""Descriptive performance statistics, not investment signals."""
import json
from pathlib import Path

def metrics(row, hours):
    if hours <= 0: raise ValueError('invalid evaluation duration')
    trades=row['trades']; n=len(trades)
    if n!=row['closed']: raise ValueError('trade count mismatch')
    win=[t['pnl'] for t in trades if t['pnl']>0]
    loss=[t['pnl'] for t in trades if t['pnl']<0]
    gross_profit=sum(win); gross_loss=-sum(loss)
    realized=sum(t['pnl'] for t in trades)
    by={}
    for t in trades: by[t['symbol']]=by.get(t['symbol'],0)+abs(t['pnl'])
    total=sum(by.values())
    opened=len(row['open_positions']) if 'open_positions' in row else row['open']
    return dict(method=row['method'],cost_multiplier=row['cost_multiplier'],equity=row['equity'],
        return_pct=100*row['net']/150,realized=realized,unrealized=row['net']-realized,
        closed=n,open=opened,win_rate_pct=100*len(win)/n if n else None,
        expectancy=realized/n if n else None,profit_factor=gross_profit/gross_loss if gross_loss>0 else None,
        drawdown_pct=100*row['drawdown'],exposure_pct=100*row['exposure_hours']/hours,
        asset_count=len(by),max_asset_abs_pnl_share=max(by.values())/total if total else None)

if __name__=='__main__':
    root=Path(__file__).resolve().parent
    a=json.loads((root/'samples/audit-2026-11-20_30.json').read_text())
    actual=[metrics(r,a['evaluation_hours']) for r in a['results']]
    expected=json.loads((root/'samples/metrics-2026-11-20_30.json').read_text())['metrics']
    from compare_replay import check
    for x,y in zip(actual,expected,strict=True):
        for k,v in y.items(): check(x[k],v,k)
    print('PASS: descriptive metrics agree across 8 scenarios; diagnostic only.')
