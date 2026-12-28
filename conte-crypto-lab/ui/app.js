'use strict';
const ROOT="https://raw.githubusercontent.com/conterb80/crypto-conte-live/conte-crypto-lab/conte-crypto-lab/";
const C=window.LabCore,$=id=>document.getElementById(id),fmt=n=>Number(n).toLocaleString("it-IT"),dateFmt=d=>d?new Date(d+"T00:00:00Z").toLocaleDateString("it-IT",{day:"2-digit",month:"short",year:"numeric",timeZone:"UTC"}):"—";
let status=null,info=null,live=false,allDays=false,marketRows=[],selected="BTC",active="home",generation=0;
function price(n){return n.toLocaleString("it-IT",{maximumFractionDigits:n>=100?2:n>=1?4:8});}
function pct(n){return (n>0?"+":"")+n.toLocaleString("it-IT",{minimumFractionDigits:2,maximumFractionDigits:2})+"%";}
function tone(n){return n>0?"positive":n<0?"negative":"unchanged";}
async function get(url){const c=new AbortController(),timer=setTimeout(()=>c.abort(),12000);try{const r=await fetch(url,{cache:"no-store",signal:c.signal});if(!r.ok)throw Error("HTTP "+r.status);return await r.json();}finally{clearTimeout(timer);}}
function tag(label,kind){const x=document.createElement("span");x.className="pill "+kind;x.textContent=label;return x;}
function archiveRow(date,label,kind){const x=document.createElement("div");x.className="archive-row";const a=document.createElement("span");a.textContent=dateFmt(date);x.append(a,tag(label,kind));return x;}
function renderArchive(){
 if(!info)return;
 $("archiveSummary").textContent=fmt(status.verified_rows)+" candele · "+status.valid_days+" giorni";
 $("archiveNote").textContent=live?"Registro remoto letto. Date UTC.":"Copia locale, non verificata ora.";
 const issues=$("issues");issues.replaceChildren();
 for(const x of status.errors){const el=document.createElement("div");el.className="issue";el.textContent=(x.date_utc??"Errore")+": "+(x.error??"Errore segnalato");issues.append(el);}
 const list=$("daylist");list.replaceChildren();let days=[...info.allDates].reverse();$("more").hidden=days.length<=30;$("more").textContent=allDays?"Mostra ultime 30":"Mostra tutte le giornate";
 if(!allDays)days=days.slice(0,30);
 for(const d of days){const todayAwaited=d===info.yesterday&&info.label==="Aggiornamento atteso";list.append(info.valid.has(d)?archiveRow(d,"480/480","good"):info.bad.has(d)?archiveRow(d,"Non valido","bad"):archiveRow(d,todayAwaited?"In attesa":"Mancante",todayAwaited?"warn":"bad"));}
}
function render(){
 if(!status||!info)return;
 $("statusBox").dataset.tone=info.tone;$("health").textContent=info.label;$("statusNote").textContent=info.note;$("action").textContent=info.action;
 $("checked").textContent=(live?"Registro: ":"Copia del registro: ")+new Date(status.checked_at_utc).toLocaleString("it-IT");
 $("validDays").textContent=info.validated;$("devDays").textContent=info.dev+"/60";$("evalDays").textContent=info.evaluation+"/30";$("gaps").textContent=info.gaps.length;
 $("progress").style.width=(100*info.validated/90)+"%";$("progressBar").setAttribute("aria-valuenow",info.validated);
 $("windowState").textContent=info.ready?"Campione completo":"Raccolta";
 $("windowNote").textContent=info.ready?"Campione completo: occorre una valutazione manuale separata.":info.future+" giorni futuri non ancora trascorsi. Valutazione non prima dell'8 marzo 2027, con archivio completo e richiesta manuale.";
 $("researchNote").textContent=info.ready?"Campione completo. Nessun risultato H1 pubblicato: valutazione manuale da autorizzare.":"Valutazione storica non avviata. "+info.validated+"/90 giorni validati; primo giorno utile 8 marzo 2027.";
 $("rows").textContent=fmt(status.verified_rows);$("rowDetail").textContent=fmt(status.expected_rows)+" attese nel registro";$("latest").textContent=dateFmt(status.latest_valid_day);
 renderArchive();
}
function renderMarket(){
 const list=$("marketList");list.replaceChildren();if(!marketRows.length){$("detail").hidden=true;return;}
 const query=$("search").value.trim().toUpperCase(),sort=$("sort").value;
 let rows=marketRows.filter(r=>r.symbol.includes(query));
 if(sort==="change")rows.sort((a,b)=>b.change-a.change||a.symbol.localeCompare(b.symbol));
 else if(sort==="changeAsc")rows.sort((a,b)=>a.change-b.change||a.symbol.localeCompare(b.symbol));
 else rows.sort((a,b)=>a.symbol.localeCompare(b.symbol));
 const head=document.createElement("div");head.className="market-heading";for(const t of ["Asset","Chiusura USDT","Var. 24h"]){const el=document.createElement("span");el.textContent=t;head.append(el);}list.append(head);
 for(const r of rows){const btn=document.createElement("button");btn.type="button";btn.className="asset-row";btn.setAttribute("aria-pressed",r.symbol===selected);btn.dataset.symbol=r.symbol;
  for(const [text,cls] of [[r.symbol,""],[price(r.close),""],[pct(r.change),tone(r.change)]]){const e=document.createElement("span");e.textContent=text;e.className=cls;btn.append(e);}
  btn.addEventListener("click",()=>{selected=r.symbol;renderMarket();$("detail").scrollIntoView({block:"start"});});list.append(btn);}
 if(!rows.length){const p=document.createElement("p");p.textContent="Nessun asset trovato.";list.append(p);}
 const detail=rows.find(r=>r.symbol===selected);$("detail").hidden=!detail;if(detail){$("detail").hidden=false;$("detailTitle").textContent=detail.symbol+" / USDT";for(const k of ["open","high","low"])$(k).textContent=price(detail[k]);if(active==="markets")drawChart(detail);}
}
function drawChart(data){
 const c=$("chart"),w=Math.max(200,c.clientWidth),h=142,ratio=Math.min(3,window.devicePixelRatio||1);c.width=Math.round(w*ratio);c.height=Math.round(h*ratio);const ctx=c.getContext("2d");ctx.scale(ratio,ratio);ctx.clearRect(0,0,w,h);
 const v=data.closes,min=Math.min(...v),max=Math.max(...v),span=max-min||Math.max(Math.abs(min)*.001,1e-8),lo=min-(max===min?span/2:0),pad=13;
 ctx.strokeStyle="#2a3a50";ctx.lineWidth=1;for(let i=1;i<=3;i++){let y=pad+(h-pad*2)*i/4;ctx.beginPath();ctx.moveTo(pad,y);ctx.lineTo(w-pad,y);ctx.stroke();}
 ctx.beginPath();v.forEach((y,i)=>{const xx=pad+(w-pad*2)*i/(v.length-1),yy=h-pad-(y-lo)/span*(h-pad*2);i===0?ctx.moveTo(xx,yy):ctx.lineTo(xx,yy);});ctx.strokeStyle="#64c8e8";ctx.lineWidth=2.2;ctx.lineJoin="round";ctx.lineCap="round";ctx.stroke();
 c.setAttribute("aria-label",data.symbol+": 24 chiusure orarie, minimo "+price(min)+", massimo "+price(max)+" USDT");
}
async function loadMarket(g){
 marketRows=[];$("marketList").replaceChildren();$("detail").hidden=true;$("marketLabel").textContent="Ultime candele chiuse";$("marketNote").textContent="Verifica dei file giornalieri…";$("homeMarket").textContent="Verifica dei dati di mercato…";
 if(!live||!info||!status.latest_valid_day){$("marketNote").textContent="Mercato non disponibile: registro remoto non verificato.";$("homeMarket").textContent="Mercato non disponibile senza registro remoto.";return;}
 const record=info.valid.get(status.latest_valid_day),prev=info.valid.get(C.day(C.ms(status.latest_valid_day)-C.DAY));
 if(!record||!prev){$("marketNote").textContent="Servono due giorni consecutivi validati.";$("homeMarket").textContent="Dati consecutivi insufficienti.";return;}
 try{const [a,b]=await Promise.all([get(ROOT+"archive/daily/"+record.date_utc+".json"),get(ROOT+"archive/daily/"+prev.date_utc+".json")]);
 const [one,two]=await Promise.all([C.verifyDay(a,record),C.verifyDay(b,prev)]);if(g!==generation)return;
 marketRows=C.market(one,two);$("marketLabel").textContent="Chiusura del "+dateFmt(record.date_utc);
 $("marketNote").textContent="20 mercati verificati · variazione su 24 ore UTC."+(!info.fresh?" Ultima giornata disponibile, non aggiornata.":"");
 $("homeMarket").textContent="20/20 mercati verificati · "+dateFmt(record.date_utc)+". Consulta prezzi di chiusura e variazioni, senza segnali.";
 renderMarket();
 }catch(e){if(g!==generation)return;$("marketNote").textContent="Dati non disponibili o non verificati: "+e.message;$("homeMarket").textContent="Verifica dei file di mercato non riuscita.";marketRows=[];renderMarket();}
}
async function refresh(){
 const g=++generation;$("refresh").disabled=true;
 try{const remote=await get(ROOT+"archive/status.json");const validated=C.summarize(remote,Date.now(),true);status=remote;info=validated;live=true;try{localStorage.setItem("conte-lab-status-v2",JSON.stringify(status));}catch(e){}}
 catch(e){live=false;status=null;info=null;try{const cached=JSON.parse(localStorage.getItem("conte-lab-status-v2"));if(cached){info=C.summarize(cached,Date.now(),false);status=cached;}}catch(e){}
 if(!status){try{const bundled=await get("/lab-snapshot.json");info=C.summarize(bundled,Date.now(),false);status=bundled;}catch(e){}}}
 if(status)render();else{$("health").textContent="Registro non disponibile";$("statusBox").dataset.tone="bad";$("statusNote").textContent="Impossibile leggere un registro valido.";$("action").textContent="Verifica connessione";$("checked").textContent="—";}
 await loadMarket(g);if(g===generation)$("refresh").disabled=false;
}
async function history(){
 const body=$("results");body.replaceChildren();
 try{const r=await get("/lab-assessment.json");if(r.protocol!=="v0.1"||!Array.isArray(r.methods)||r.methods.length!==2||r.decision!=="no_strategy_promoted"||r.methods.some(m=>!Array.isArray(m.returns_pct)||m.returns_pct.length!==4||!m.returns_pct.every(Number.isFinite)))throw Error("Report incompatibile");
 for(const [i,name] of ["2024","2025","Gen–Ago 2026","Set–Nov 2026"].entries()){const tr=document.createElement("tr");[name,...r.methods.map(m=>pct(m.returns_pct[i]))].forEach((v,j)=>{const td=document.createElement("td");td.textContent=v;if(j)td.className=tone(r.methods[j-1].returns_pct[i]);tr.append(td);});body.append(tr);}
 }catch(e){const tr=document.createElement("tr"),td=document.createElement("td");td.colSpan=3;td.textContent="Report non disponibile.";tr.append(td);body.append(tr);}
}
function go(id){if(!["home","wallet","markets","archive","research"].includes(id))return;active=id;for(const x of ["home","wallet","markets","archive","research"])$(x).hidden=x!==id;document.querySelectorAll("nav button").forEach(b=>b.dataset.go===id?b.setAttribute("aria-current","page"):b.removeAttribute("aria-current"));window.scrollTo(0,0);if(id==="markets")renderMarket();}
document.querySelectorAll("[data-go]").forEach(b=>b.addEventListener("click",()=>go(b.dataset.go)));$("more").addEventListener("click",()=>{allDays=!allDays;renderArchive();});$("refresh").addEventListener("click",refresh);$("search").addEventListener("input",renderMarket);$("sort").addEventListener("change",renderMarket);window.addEventListener("resize",()=>{if(active==="markets"){let d=marketRows.find(x=>x.symbol===selected);if(d)drawChart(d);}});
const fixedOrigin=['crypto-conte-2-0-laboratorio.vercel.app','crypto-conte-2-0-laboratorio-conterb80-8649.vercel.app'].includes(location.hostname);
if(fixedOrigin){document.title="Crypto Conte 2.0";$("app-mode").textContent="Registro e laboratorio";$("app-footer").textContent="CRYPTO CONTE · Portafoglio e laboratorio · Nessun ordine reale";}
const initialTab=new URLSearchParams(location.search).get("tab");if(initialTab==="lab")location.replace("/legacy.html?tab=lab");else if(initialTab==="wallet")go("wallet");else if(initialTab==="markets"||initialTab==="market")go("markets");else if(initialTab==="research")go("research");
refresh();history();if("serviceWorker"in navigator)navigator.serviceWorker.register("/sw.js").catch(()=>{});
