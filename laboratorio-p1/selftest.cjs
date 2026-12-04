'use strict';
const fs=require('node:fs'),path=require('node:path'),os=require('node:os');
const {coreProspective}=require('./core-prospective.cjs');
const {report,readDay,ASSETS,START,WARM}=require('./run-p1.cjs');
const H=3600000;
function check(v,label){if(!v)throw Error('FAIL '+label);console.log('PASS '+label)}
function dataset(n,crash=false){const series={};for(const k of ASSETS){series[k]=Array.from({length:n},(_,i)=>{let c=i<215?100-i*.02:95.7-(i-215)*.01;if(i===239)c=103;if(i>=240)c=103+(i-240)*.01;let l=c-.55,h=c+.55;if(crash&&i===241){l=90;h=120}return [WARM+i*H,c,h,l,c,1000]})}return {start:WARM,end:WARM+n*H,assets:ASSETS,series}}
let d=dataset(241),r=coreProspective(d).simulate('cross',START,d.end);
check(r.open.length===2&&r.closed===0,'open positions retained');
check(Math.abs(r.realizedPnl+r.unrealizedPnl-r.pnl)<1e-7,'realized/unrealized accounting');
let c=coreProspective(d).simulate('cash',START,d.end);check(c.final===150&&c.closed===0,'cash control');
d=dataset(242,true);r=coreProspective(d).simulate('cross',START,d.end);check(r.closed===2&&r.trades.every(t=>t.reason==='stop'),'stop before target in same bar');
d=dataset(265);r=coreProspective(d).simulate('cross',START,d.end);check(r.closed===2&&r.trades.every(t=>t.reason==='24h'),'24h exit');
d=dataset(264);let q=report(d);check(q.days===1&&q.virtualOnly&&q.results.length===4&&q.results.filter(x=>x.strategy!=='cash').every(x=>x.assessment==='insufficient_observations'),'four methods and minimum observation gate');
let bad=dataset(264);bad.series.BTC.pop();let reject=false;try{coreProspective(bad)}catch(e){reject=true}check(reject,'missing candle rejected');
const root=fs.mkdtempSync(path.join(os.tmpdir(),'p1-'));
try{
 const dir=path.join(root,'warmup');fs.mkdirSync(dir);
 const prefix=new Date(WARM).toISOString().slice(0,10);
 for(let i=0;i<4;i++){const markets={};for(const s of ASSETS.slice(i*5,i*5+5)){markets[s+'USDT']=d.series[s].slice(0,24).map(x=>[...x,x[0]+H-1])}fs.writeFileSync(path.join(dir,prefix+'-'+'abcd'[i]+'.json'),JSON.stringify({schema:1,protocol:'P1',fromUTC:new Date(WARM).toISOString(),toExclusiveUTC:new Date(WARM+24*H).toISOString(),markets,errors:{}}))}
 let series=Object.fromEntries(ASSETS.map(s=>[s,[]]));readDay(root,WARM,series);check(Object.values(series).every(a=>a.length===24),'archive 480 closed hours accepted');
 const f=path.join(dir,prefix+'-a.json'),part=JSON.parse(fs.readFileSync(f,'utf8'));part.markets.AAVEUSDT[0][6]++;fs.writeFileSync(f,JSON.stringify(part));reject=false;try{readDay(root,WARM,Object.fromEntries(ASSETS.map(s=>[s,[]])))}catch(e){reject=true}check(reject,'invalid archive close timestamp rejected');
}finally{fs.rmSync(root,{recursive:true,force:true})}
