'use strict';
const fs=require('node:fs'),path=require('node:path');
const {coreProspective}=require('./core-prospective.cjs');
const H=3600000,DAY=24*H,START=Date.parse('2026-12-05T00:00:00Z'),WARM=START-10*DAY;
const ASSETS=Object.freeze(['AAVE','ADA','ARB','ATOM','AVAX','BTC','DOGE','DOT','ETH','FIL','INJ','LINK','LTC','NEAR','OP','RENDER','SOL','SUI','UNI','XRP']);
const METHODS=['cash','d','d-btc','cross'];
function iso(t){return new Date(t).toISOString()}
function day(t){return iso(t).slice(0,10)}
const WARM_SPLIT=Date.parse('2026-12-04T10:00:00Z');
function readRange(root,dir,prefix,from,to,series){
 const folder=path.join(root,dir),seen=new Set(),count=(to-from)/H;
 if(!Number.isInteger(count)||count<=0)throw Error('Invalid range');
 const files=['a','b','c','d'].map(x=>prefix+'-'+x+'.json');
 for(const file of files){
  const d=JSON.parse(fs.readFileSync(path.join(folder,file),'utf8'));
  if(d.schema!==1||d.protocol!=='P1'||Date.parse(d.fromUTC)!==from||Date.parse(d.toExclusiveUTC)!==to||!d.markets||Object.keys(d.errors||{}).length)throw Error('Invalid metadata '+file);
  for(const [market,rows] of Object.entries(d.markets)){
   const symbol=market.endsWith('USDT')?market.slice(0,-4):'';
   if(!ASSETS.includes(symbol)||seen.has(symbol)||!Array.isArray(rows)||rows.length!==count)throw Error('Missing/duplicate/invalid market '+file+' '+market);
   seen.add(symbol);
   for(let j=0;j<count;j++){
    const r=rows[j],openTime=from+j*H;
    if(!Array.isArray(r)||r.length<7||r[0]!==openTime||r[6]!==openTime+H-1)throw Error('Bad timestamp '+market+' '+iso(openTime));
    const v=r.slice(1,6).map(Number);
    if(!r.slice(1,6).every(x=>typeof x==='number'||(typeof x==='string'&&x.trim()!==''))||!v.every(Number.isFinite)||Math.min(...v.slice(0,4))<=0||v[1]<Math.max(v[0],v[2],v[3])||v[2]>Math.min(v[0],v[1],v[3])||v[4]<0)throw Error('Bad OHLCV '+market+' '+iso(openTime));
    series[symbol].push([openTime,...v]);
   }
  }
 }
 if(seen.size!==ASSETS.length)throw Error('Incomplete universe '+prefix+' '+seen.size+'/20');
}
function readDay(root,t,series){readRange(root,t<START?'warmup':'daily',day(t),t,t+DAY,series)}
function report(data){
 const c=coreProspective(data),days=(data.end-START)/DAY;
 const results=METHODS.map(method=>{
  const r=c.simulate(method,START,data.end),first=days>=30?c.simulate(method,START,START+30*DAY):null,second=days>=60?c.simulate(method,START+30*DAY,START+60*DAY):null;
  const gates={minimumDays:days>=60,minimumClosed:r.closed>=50,netPositive:r.final>150,first30Positive:first===null?null:first.final>150,second30Positive:second===null?null:second.final>150,drawdownWithinLimit:r.maxDrawdownPct<=8};
  return {...r,windows:[first,second].map(w=>w?{initial:w.initial,final:w.final,pnl:w.pnl,closed:w.closed,maxDrawdownPct:w.maxDrawdownPct}:null),gates,assessment:method==='cash'?'control':days<60||r.closed<50?'insufficient_observations':Object.values(gates).every(x=>x===true)?'criteria_met_review_required':'criteria_not_met'};
 });
 return {schema:1,protocol:'P1',engine:'prospective-1',currency:'USDT',virtualOnly:true,warmupStartUTC:iso(data.start),evaluationStartUTC:iso(START),asOfExclusiveUTC:iso(data.end),days,assets:ASSETS,marketHours:days*24*ASSETS.length,results,automaticPromotion:false};
}
function run(root,through){
 if(!/^\d{4}-\d{2}-\d{2}$/.test(through))throw Error('Specify last complete UTC day YYYY-MM-DD');
 const t=Date.parse(through+'T00:00:00Z'),end=t+DAY;
 if(!Number.isFinite(t)||day(t)!==through||t<START||end>Date.now())throw Error('Invalid or unfinished UTC day');
 const series=Object.fromEntries(ASSETS.map(s=>[s,[]]));
 readRange(root,'warmup','initial',WARM,WARM_SPLIT,series);
 readRange(root,'warmup','tail',WARM_SPLIT,START,series);
 for(let i=START;i<end;i+=DAY)readDay(root,i,series);
 return report({assets:ASSETS,start:WARM,end,series});
}
module.exports={run,report,readDay,readRange,ASSETS,START,WARM,WARM_SPLIT};
if(require.main===module){
 try{
 const [root,through,out]=process.argv.slice(2);
 if(!root||!through||!out)throw Error('Usage: node run-p1.cjs ARCHIVE YYYY-MM-DD REPORT.json');
 const result=run(root,through),tmp=out+'.tmp';
 fs.writeFileSync(tmp,JSON.stringify(result,null,2)+'\n');fs.renameSync(tmp,out);
 console.log('P1: '+result.days+' completed days; '+result.marketHours+' validated market hours. Virtual only.');
 }catch(e){console.error('P1 stopped: '+e.message);process.exitCode=1;}
}
