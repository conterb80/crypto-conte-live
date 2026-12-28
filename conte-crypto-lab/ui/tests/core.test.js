const {test}=require('node:test');
const assert=require('node:assert/strict');
const C=require('../core.js');
const now=Date.parse('2026-12-29T00:30:00Z');
const fakeHash='a'.repeat(64);
function status(last,nowValue=now,missing=[]){
 const days=C.dates(C.FIRST,last).filter(d=>!missing.includes(d)).map(date_utc=>({date_utc,rows:480,sha256:fakeHash}));
 return {schema:1,mode:'data_quality_only',strategy_execution:false,real_orders:false,first_utc:C.FIRST,last_expected_utc:last,checked_at_utc:new Date(nowValue).toISOString(),expected_days:days.length+missing.length,expected_rows:(days.length+missing.length)*480,days,valid_days:days.length,verified_rows:days.length*480,latest_valid_day:days.at(-1)?.date_utc??null,complete:!missing.length,missing,invalid:[],errors:[],health:missing.length?'degraded':'ok'};
}
async function fixture(date,close){
 const start=C.ms(date),markets=Object.fromEntries(C.ASSETS.map(s=>[s,Array.from({length:24},(_,i)=>[start+i*C.H,'10','20','5',String(close),'100',start+(i+1)*C.H-1])]));
 const sha256=await C.sha256(markets);
 return [{schema:1,date_utc:date,source:'Binance public spot REST',interval:'1h',from_ms:start,to_exclusive_ms:start+C.DAY,row_count:480,sha256,markets},{date_utc:date,rows:480,sha256}];
}
test('fixed chronological window is 60 + 30 days',()=>{assert.equal(C.dates(C.FIRST,C.DEV_END).length,60);assert.equal(C.dates(C.EVAL_START,C.LAST).length,30)});
test('waiting before daily collection; missing elapsed day distinct from future',()=>{const r=C.summarize(status('2026-12-27'),now);assert.equal(r.validated,20);assert.equal(r.future,69);assert.equal(r.gaps.length,1);assert.equal(r.label,'Aggiornamento atteso');assert.equal(r.ready,false)});
test('fresh coverage and correct totals',()=>{const r=C.summarize(status('2026-12-28'),now);assert.equal(r.label,'Dati aggiornati');assert.equal(r.validated,21);assert.equal(r.gaps.length,0);assert.equal(r.fresh,true)});
test('late collection flagged',()=>{const t=Date.parse('2026-12-29T08:01:00Z');assert.equal(C.summarize(status('2026-12-27',t),t).tone,'bad')});
test('unverified fallback never reports success',()=>{const r=C.summarize(status('2026-12-28'),now,false);assert.equal(r.fresh,false);assert.equal(r.label,'Copia non verificata')});
test('missing historical day is error',()=>{const r=C.summarize(status('2026-12-28',now,['2026-12-22']),now);assert.equal(r.tone,'bad');assert.equal(r.gaps.length,1)});
test('inconsistent counts rejected',()=>{const s=status('2026-12-28');s.verified_rows++;assert.throws(()=>C.validateStatus(s,now))});
test('duplicate dates rejected',()=>{const s=status('2026-12-28');s.days[2]=s.days[1];assert.throws(()=>C.validateStatus(s,now))});
test('day in the future rejected',()=>{assert.throws(()=>C.validateStatus(status('2026-12-29'),now))});
test('ready only after all 90 validated, fresh and remote',()=>{const t=Date.parse('2027-03-08T10:00:00Z');const s=status(C.LAST,t);assert.equal(C.summarize(s,t).ready,true);assert.equal(C.summarize(s,t,false).ready,false);assert.equal(C.summarize(s,t+C.DAY).ready,false)});
test('two synthetic files integrity and descriptive changes',async()=>{const [a,ar]=await fixture('2026-12-28',12),[b,br]=await fixture('2026-12-27',10);await C.verifyDay(a,ar,now);await C.verifyDay(b,br,now);const m=C.market(a,b);assert.equal(m.length,20);assert.ok(Math.abs(m[0].change-20)<1e-8);assert.equal(m[0].closes.length,24)});
test('tampered checksum rejected',async()=>{const [a,ar]=await fixture('2026-12-28',12);a.markets.BTC[5][4]='13';await assert.rejects(C.verifyDay(a,ar,now),/SHA-256/)});
test('bad timestamps rejected',async()=>{const [a,ar]=await fixture('2026-12-28',12);a.markets.BTC[0][0]++;await assert.rejects(C.verifyDay(a,ar,now))});
test('bad OHLC rejected',async()=>{const [a,ar]=await fixture('2026-12-28',12);a.markets.BTC[0][2]='1';await assert.rejects(C.verifyDay(a,ar,now))});
test('incomplete market rejected',async()=>{const [a,ar]=await fixture('2026-12-28',12);a.markets.BTC.pop();await assert.rejects(C.verifyDay(a,ar,now))});
test('nonconsecutive file rejected',async()=>{const [a]=await fixture('2026-12-28',12),[b]=await fixture('2026-12-26',10);assert.throws(()=>C.market(a,b))});
