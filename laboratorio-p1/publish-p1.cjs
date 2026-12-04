'use strict';
const fs=require('node:fs'),path=require('node:path');
const {readRange,readDay,report,ASSETS,START,WARM,WARM_SPLIT}=require('./run-p1.cjs');
const H=3600000,DAY=24*H,root=__dirname;
function save(name,d){const p=path.join(root,name);fs.writeFileSync(p+'.tmp',JSON.stringify(d,null,2)+'\n');fs.renameSync(p+'.tmp',p)}
const now=Date.now(),expected=Math.floor(now/DAY)*DAY,endGoal=Math.max(START,expected);
const series=Object.fromEntries(ASSETS.map(s=>[s,[]]));
let end=START,phase='waiting',detail='',warmupHours=0,last=null;
try{
 readRange(root,'warmup','initial',WARM,WARM_SPLIT,series);warmupHours=226;
 if(now<START){detail='In attesa delle ultime ore del warmup';}
 else{
  readRange(root,'warmup','tail',WARM_SPLIT,START,series);warmupHours=240;
  for(let t=START;t<endGoal;t+=DAY){
   const daySeries=Object.fromEntries(ASSETS.map(s=>[s,[]]));
   readDay(root,t,daySeries);
   for(const s of ASSETS)series[s].push(...daySeries[s]);
   end=t+DAY;
  }
  phase=end>START?'ready':'waiting';detail=end>START?'Archivio completo fino al giorno UTC indicato':'In attesa del primo giorno completo';
 }
}catch(e){phase='incomplete';detail=String(e.message).replaceAll(root,'archive').slice(0,250);}
if(end>START&&warmupHours===240){last=report({assets:ASSETS,start:WARM,end,series});save('report.json',last);}
const status={schema:1,protocol:'P1',virtualOnly:true,phase,detail,warmupHours,warmupExpected:240,expectedThroughExclusiveUTC:new Date(endGoal).toISOString(),asOfExclusiveUTC:last?last.asOfExclusiveUTC:null,days:last?last.days:0,markets:20,automaticPromotion:false};
save('status.json',status);console.log(JSON.stringify(status));
