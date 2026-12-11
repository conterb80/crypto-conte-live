// Diagnostic audit, no network or order execution. Input: persisted 7-column hourly rows.
function audit(series,start,end){
 const H=3600000, assets=Object.keys(series).sort(),first=series.BTC[0][0];
 function signals(rows,method,independent){
  let out={};const q=[];
  for(let i=0;i<rows.length;i+=4){const b=rows.slice(i,i+4);if(b.length!==4)break;q.push([b[0][0],b[0][1],Math.max(...b.map(x=>x[2])),Math.min(...b.map(x=>x[3])),b[3][4]]);}
  for(let j=42;j<q.length;j++){
   let x=q[j], hit=false, d;
   if(!independent){
    hit=method==="M1"?x[4]>Math.max(...q.slice(j-42,j).map(y=>y[2])):q[j-1][4]<=.95*q[j-7][4]&&x[4]>q[j-1][2];
    let tr=0;for(let k=j-13;k<=j;k++){let y=q[k],z=q[k-1];tr+=Math.max(y[2]-y[3],Math.abs(y[2]-z[4]),Math.abs(y[3]-z[4]));}d=Math.max(2*tr/14,.02*x[4]);
   }else{
    const i=j*4, close=rows[i+3][4], prev=rows[i-1][4];
    hit=method==="M1"?close>Math.max(...rows.slice(i-168,i).map(r=>r[2])):prev<=.95*rows[i-25][4]&&close>Math.max(...rows.slice(i-4,i).map(r=>r[2]));
    let sum=0;for(let k=i-52;k<=i;k+=4){let block=rows.slice(k,k+4),hi=Math.max(...block.map(r=>r[2])),lo=Math.min(...block.map(r=>r[3])),p=rows[k-1][4];sum+=Math.max(hi,p)-Math.min(lo,p);}
    d=Math.max(2*sum/14,.02*close);
   }
   if(hit)out[x[0]+4*H]=[x[4],d];
  }return out;
 }
 const maps={}, checks={};
 for(const m of ["M1","M2"]){maps[m]={};let total=0,evaluation=0;for(const s of assets){let a=signals(series[s],m,false),b=signals(series[s],m,true);let keys=Object.keys(a);if(keys.length!==Object.keys(b).length||keys.some(k=>!b[k]||a[k].some((v,i)=>Math.abs(v-b[k][i])>1e-10)))throw Error("signal discrepancy "+s+" "+m);maps[m][s]=a;total+=keys.length;evaluation+=keys.filter(t=>+t>=start&&+t<end).length;}checks[m]={matched_markets:assets.length,all_signals:total,evaluation_signals:evaluation};}
 function run(method,mult){
  let fee=.0025*mult,slip=.001*mult,buy=p=>p*(1+slip)*(1+fee),sell=p=>p*(1-slip)*(1-fee),cash=150,peak=150,dd=0,paused=false,pos={},trades=[],skipped=0,exposure=0,equity=150,maxPositions=0,maxOrder=0,maxPlannedRiskFraction=0;
  let mark=p=>cash+Object.entries(pos).reduce((a,[s,v])=>a+v.qty*sell(p[s]),0);
  function risk(v){peak=Math.max(peak,v);dd=Math.max(dd,1-v/peak);if(dd>=.08&&["M1","M2"].includes(method))paused=true;}
  function close(s,t,raw,reason){let p=pos[s];delete pos[s];let proceeds=p.qty*sell(raw);cash+=proceeds;trades.push({symbol:s,entry_time:p.t,exit_time:t,entry:p.entry,exit:raw,reason,pnl:proceeds-p.cost});}
  for(let t=start;t<end;t+=H){const i=(t-first)/H,bars=Object.fromEntries(assets.map(s=>[s,series[s][i]])),opens=Object.fromEntries(assets.map(s=>[s,bars[s][1]]));risk(mark(opens));
   if(method==="BTC"&&t===start){pos.BTC={qty:cash/buy(opens.BTC),t,entry:opens.BTC,cost:cash};cash=0;}
   if(["M1","M2"].includes(method)){
    for(const [s,p] of Object.entries(pos)){let o=opens[s];if(o<=p.stop)close(s,t,o,"gap_stop");else if(o>=p.target)close(s,t,p.target,"gap_target_conservative");else if(t-p.t>=72*H)close(s,t,o,"expiry");}
    risk(mark(opens));
    for(const s of assets){let sig=maps[method][s][t];if(!sig)continue;if(paused||pos[s]||Object.keys(pos).length>=2){skipped++;continue;}let [ref,d]=sig,o=opens[s],stop=ref-d,target=ref+2*d;if(!(0<stop&&stop<o&&o<target)){skipped++;continue;}let loss=buy(o)-sell(stop);if(loss<=0||sell(target)<=buy(o)){skipped++;continue;}let eq=mark(opens),oldRisk=Object.values(pos).reduce((a,p)=>a+p.qty*Math.max(0,buy(p.entry)-sell(p.stop)),0),budget=Math.min(.005*eq,Math.max(0,.01*eq-oldRisk)),qty=Math.min(40/buy(o),cash/buy(o),budget/loss),cost=qty*buy(o);if(cost<10){skipped++;continue;}maxOrder=Math.max(maxOrder,cost);maxPlannedRiskFraction=Math.max(maxPlannedRiskFraction,qty*loss/eq);pos[s]={qty,t,entry:o,cost,stop,target};cash-=cost;}
    maxPositions=Math.max(maxPositions,Object.keys(pos).length);
    if(Object.keys(pos).length)exposure++;
    for(const [s,p] of Object.entries(pos)){let b=bars[s],hs=b[3]<=p.stop,ht=b[2]>=p.target;if(hs)close(s,t+H,p.stop,ht?"ambiguous_stop_first":"stop");else if(ht)close(s,t+H,p.target,"target");}
   }else if(Object.keys(pos).length)exposure++;
   equity=mark(Object.fromEntries(assets.map(s=>[s,bars[s][4]])));risk(equity);if(cash< -1e-8||!Number.isFinite(equity))throw Error("accounting");
  }
  const realized=trades.reduce((a,p)=>a+p.pnl,0),unrealized=Object.entries(pos).reduce((a,[s,p])=>a+p.qty*sell(series[s][(end-first)/H-1][4])-p.cost,0);if(Math.abs(equity-150-realized-unrealized)>1e-8)throw Error("ledger mismatch");if(maxPositions>2||maxOrder>40+1e-9||maxPlannedRiskFraction>.005+1e-9)throw Error("risk limit");
  return {method,cost_multiplier:mult,equity,net:equity-150,drawdown:dd,closed:trades.length,wins:trades.filter(x=>x.pnl>0).length,open:Object.keys(pos).length,skipped,exposure_hours:exposure,realized,unrealized,maxPositions,maxOrder,maxPlannedRiskFraction,trades};
 }
 return {checks,results:["M1","M2","BTC","CASH"].flatMap(m=>[run(m,1),run(m,2)])};
}
module.exports={audit};
