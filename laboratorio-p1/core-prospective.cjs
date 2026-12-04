function coreProspective(data){
 const H=3600000,fee=.0025,slip=.001,buy=(1+slip)*(1+fee),sell=(1-slip)*(1-fee),initial=150;
 const keys=data.assets.slice().sort(),count=(data.end-data.start)/H;
 if(!keys.includes("BTC")||count<200||!Number.isInteger(count))throw Error("Invalid dataset");
 const bars={};for(const s of keys){let a=data.series[s];if(!Array.isArray(a)||a.length!==count||!a.every((x,i)=>x.length===6&&x.every(Number.isFinite)&&x[0]===data.start+i*H&&x[3]>0&&x[2]>=Math.max(x[1],x[4])&&x[3]<=Math.min(x[1],x[4])&&x[5]>=0))throw Error("Invalid or missing bars "+s);let e20=a[0][4],e50=e20;bars[s]=a.map((x,i)=>{const [t,o,h,l,c,q]=x;e20=c*2/21+e20*19/21;e50=c*2/51+e50*49/51;let atr=null,vol=null,tr24=null;if(i>=24){let ar=0,vs=0;for(let j=i-13;j<=i;j++)ar+=Math.max(a[j][2]-a[j][3],Math.abs(a[j][2]-a[j-1][4]),Math.abs(a[j][3]-a[j-1][4]));for(let j=i-20;j<i;j++)vs+=a[j][5];atr=ar/14;vol=vs>0?q/(vs/20):0;tr24=c/a[i-24][4]-1}return {t,o,h,l,c,q,e20,e50,atr,vol,tr24}})}
 function simulate(strategy,from,to){
  if(!["cash","d","d-btc","cross"].includes(strategy)||from<data.start+100*H||to>data.end||from>=to||from%H||to%H)throw Error("Invalid simulation parameters");
  let cash=initial,peak=initial,maxDD=0,paused=false,positions={},trades=[],history=[],skipped=0,signals=0,maxPositionsSeen=0,maxPlannedRisk=0,minCash=initial;
  let first=(from-data.start)/H,last=(to-data.start)/H-1;
  function eq(i,field){return cash+Object.entries(positions).reduce((a,[s,p])=>a+p.qty*bars[s][i][field]*sell,0)}
  function close(s,i,price,reason){const p=positions[s],net=p.qty*price*sell;cash+=net;trades.push({symbol:s,entryTime:bars[s][p.i].t,exitTime:bars[s][i].t,reason,budget:p.budget,pnl:net-p.budget,plannedRisk:p.risk});delete positions[s]}
  for(let i=first;i<=last;i++){
   // Positions carried from previous hour: known opening gaps are processed before entries.
   for(const s of Object.keys(positions)){const p=positions[s],x=bars[s][i];if(x.o<=p.stop)close(s,i,x.o,"gap-stop");else if(x.o>=p.target)close(s,i,p.target,"gap-target")}
   const openEq=eq(i,"o");if(openEq<=peak*.92)paused=true;
   // Candidates are based only on previously closed candles; no intrabar exits used to fund entries.
   if(strategy!=="cash"&&!paused){for(const s of keys){if(positions[s])continue;const a=bars[s],x=a[i-1],prev=a[i-2],b=bars.BTC[i-1];const d=x.c>x.e20&&x.e20>x.e50&&x.c>prev.h&&a.slice(i-4,i-1).some(z=>z.c<=z.e20)&&x.vol>=1;const eligible=strategy==="cross"?x.c>x.e50&&prev.c<=prev.e50&&x.tr24>0:d&&(strategy!=="d-btc"||(b.c>b.e50&&b.tr24>0));if(!eligible)continue;signals++;
    const o=a[i].o,r=2*x.atr;if(!(r/o>=.008&&r/o<=.04))continue;
    const stop=o-r,target=o+2*r,lossRate=1-stop*sell/(o*buy),existingRisk=Object.values(positions).reduce((z,p)=>z+p.risk,0);
    const allowance=Math.max(0,Math.min(openEq*.005,openEq*.01-existingRisk));
    const budget=Math.min(cash,40,allowance/lossRate);
    if(Object.keys(positions).length>=2||budget<10||!Number.isFinite(budget)){skipped++;continue}
    const p={i,stop,target,budget,qty:budget/(o*buy),risk:budget*lossRate};positions[s]=p;cash-=budget;minCash=Math.min(minCash,cash);maxPositionsSeen=Math.max(maxPositionsSeen,Object.keys(positions).length);maxPlannedRisk=Math.max(maxPlannedRisk,existingRisk+p.risk);
   }}
   // Intrabar ambiguity: assume stop first. Opening gaps were already processed.
   for(const s of Object.keys(positions)){const p=positions[s],x=bars[s][i];if(x.l<=p.stop)close(s,i,p.stop,"stop");else if(x.h>=p.target)close(s,i,p.target,"target");else if(i-p.i>=23)close(s,i,x.c,"24h");}
   const equity=eq(i,"c");peak=Math.max(peak,equity);maxDD=Math.max(maxDD,(peak-equity)/peak);if(maxDD>=.08)paused=true;
   if((data.start+(i+1)*H)%86400000===0||i===last)history.push([data.start+(i+1)*H,equity]);
  }
  const final=eq(last,"c"),pnl=final-initial,tradeSum=trades.reduce((z,x)=>z+x.pnl,0),open=Object.entries(positions).map(([symbol,p])=>({symbol,entryTime:bars[symbol][p.i].t,stop:p.stop,target:p.target,budget:p.budget,qty:p.qty,plannedRisk:p.risk,netValue:p.qty*bars[symbol][last].c*sell,unrealizedPnl:p.qty*bars[symbol][last].c*sell-p.budget})),unrealizedPnl=open.reduce((z,p)=>z+p.unrealizedPnl,0);if(minCash< -1e-8||maxPositionsSeen>2||Math.abs(tradeSum+unrealizedPnl-pnl)>1e-7||maxPlannedRisk>peak*.01+1e-8)throw Error("Accounting invariant failed");
  return {strategy,initial,final,cash,realizedPnl:tradeSum,unrealizedPnl,open,pnl,returnPct:pnl/initial*100,maxDrawdownPct:maxDD*100,paused,signals,skipped,closed:trades.length,wins:trades.filter(x=>x.pnl>0).length,maxPositionsSeen,maxPlannedRisk,history,trades};
 }
 return {simulate,assets:keys,bars:count*keys.length};
}

module.exports={coreProspective};
