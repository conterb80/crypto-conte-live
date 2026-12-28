/* Read-only dashboard helpers. Never computes H1 signals or executes a strategy. */
(function(root,factory){const core=factory();if(typeof module==="object"&&module.exports)module.exports=core;else root.LabCore=core;})(globalThis,function(){
'use strict';
const DAY=86400000,H=3600000, FIRST="2026-12-08", DEV_END="2027-02-05", EVAL_START="2027-02-06", LAST="2027-03-07";
const ASSETS=Object.freeze("AAVE ADA ARB ATOM AVAX BTC DOGE DOT ETH FIL INJ LINK LTC NEAR OP RENDER SOL SUI UNI XRP".split(" "));
const hex=x=>typeof x==="string"&&/^[a-f0-9]{64}$/.test(x);
function day(t){return new Date(t).toISOString().slice(0,10);}
function isDay(s){return typeof s==="string"&&/^\d{4}-\d{2}-\d{2}$/.test(s)&&Number.isFinite(Date.parse(s+"T00:00:00Z"))&&day(Date.parse(s+"T00:00:00Z"))===s;}
function ms(s){if(!isDay(s))throw Error("Data UTC non valida");return Date.parse(s+"T00:00:00Z");}
function dates(first,last){if(ms(last)<ms(first))return [];const n=(ms(last)-ms(first))/DAY+1;if(n>10000)throw Error("Intervallo inatteso");return Array.from({length:n},(_,i)=>day(ms(first)+i*DAY));}
function validateStatus(s,now=Date.now()){
 if(!s||s.schema!==1||s.mode!=="data_quality_only"||s.strategy_execution!==false||s.real_orders!==false||s.first_utc!==FIRST||!isDay(s.last_expected_utc)||s.last_expected_utc>=day(now)||!Number.isFinite(Date.parse(s.checked_at_utc))||Date.parse(s.checked_at_utc)>now+300000)throw Error("Registro incompatibile");
 const all=dates(s.first_utc,s.last_expected_utc);
 if(!all.length||s.expected_days!==all.length||s.expected_rows!==480*all.length||!Array.isArray(s.days)||!Array.isArray(s.missing)||!Array.isArray(s.invalid)||!Array.isArray(s.errors)||s.valid_days!==s.days.length||s.verified_rows!==480*s.days.length)throw Error("Conteggi incoerenti");
 const valid=new Map(),bad=new Map(),missing=new Set();
 for(const d of s.days){if(!all.includes(d.date_utc)||d.rows!==480||!hex(d.sha256)||valid.has(d.date_utc))throw Error("Giornata incoerente");valid.set(d.date_utc,d);}
 for(const d of s.invalid){if(!all.includes(d.date_utc)||valid.has(d.date_utc)||bad.has(d.date_utc))throw Error("Errori incoerenti");bad.set(d.date_utc,d);}
 for(const d of s.missing){if(!all.includes(d)||valid.has(d)||bad.has(d)||missing.has(d))throw Error("Giorni mancanti incoerenti");missing.add(d);}
 if(valid.size+bad.size+missing.size!==all.length||s.latest_valid_day!==([...valid.keys()].sort().at(-1)??null))throw Error("Copertura incoerente");
 const complete=bad.size===0&&missing.size===0;
 if(!["ok","degraded","error"].includes(s.health)||s.complete!==complete||(s.health==="ok"&&(!complete||s.errors.length)))throw Error("Stato incoerente");
 return {valid,bad,missing,complete};
}
function summarize(s,now=Date.now(),live=true){
 const a=validateStatus(s,now),yesterday=day(now-DAY);
 const elapsed=dates(FIRST,yesterday<LAST?yesterday:LAST);
 const future=90-elapsed.length, dev=elapsed.filter(d=>d<=DEV_END&&a.valid.has(d)).length, evaluation=elapsed.filter(d=>d>=EVAL_START&&a.valid.has(d)).length;
 const gaps=elapsed.filter(d=>!a.valid.has(d));
 const fresh=s.latest_valid_day===yesterday&&Date.parse(s.checked_at_utc)>=ms(day(now))&&a.complete&&s.health==="ok"&&s.errors.length===0;
 const beforeCollection=new Date(now).getUTCHours()<8;
 let tone="good",label="Dati aggiornati",action="Lascia lavorare",note="Tutte le giornate UTC concluse risultano presenti nel registro.";
 if(!live){tone="warn";label="Copia non verificata";action="Aggiorna";note="Il collegamento a GitHub non è disponibile. Questa copia non è uno stato aggiornato.";}
 else if(!a.complete||s.health!=="ok"||s.errors.length){tone="bad";label="Anomalia rilevata";action="Verifica raccolta";note="Il registro segnala giorni mancanti, non validi o errori.";}
 else if(!fresh){const expectedNext=beforeCollection&&s.latest_valid_day===day(now-2*DAY);tone=expectedNext?"warn":"bad";label=expectedNext?"Aggiornamento atteso":"Raccolta in ritardo";action=expectedNext?"Attendi il ciclo":"Verifica raccolta";note=expectedNext?"La giornata UTC precedente è conclusa; attendiamo il prossimo ciclo.":"Il registro non copre ancora l'ultima giornata UTC conclusa.";}
 return {valid:a.valid,bad:a.bad,gaps,elapsed:elapsed.length,future,dev,evaluation,validated:dev+evaluation,yesterday,fresh:live&&fresh,ready:live&&fresh&&dev===60&&evaluation===30,tone,label,action,note,allDates:dates(FIRST,yesterday)};
}
function stable(value){if(Array.isArray(value))return "["+value.map(stable).join(",")+"]";if(value!==null&&typeof value==="object")return "{"+Object.keys(value).sort().map(k=>JSON.stringify(k)+":"+stable(value[k])).join(",")+"}";return JSON.stringify(value);}
async function sha256(v){const bytes=new TextEncoder().encode(stable(v));return Array.from(new Uint8Array(await globalThis.crypto.subtle.digest("SHA-256",bytes)),x=>x.toString(16).padStart(2,"0")).join("");}
async function verifyDay(doc,record,now=Date.now()){
 if(!record||!isDay(record.date_utc)||record.date_utc>=day(now)||record.rows!==480||!hex(record.sha256))throw Error("Manifest giornata non valido");
 const start=ms(record.date_utc);
 if(!doc||doc.schema!==1||doc.date_utc!==record.date_utc||doc.source!=="Binance public spot REST"||doc.interval!=="1h"||doc.from_ms!==start||doc.to_exclusive_ms!==start+DAY||doc.row_count!==480||doc.sha256!==record.sha256||Object.keys(doc.markets??{}).sort().join()!==ASSETS.join())throw Error("Archivio incompatibile");
 for(const symbol of ASSETS){const rows=doc.markets[symbol];if(!Array.isArray(rows)||rows.length!==24)throw Error("Copertura mercato non valida");
  rows.forEach((r,i)=>{if(!Array.isArray(r)||r.length!==7||r[0]!==start+i*H||r[6]!==r[0]+H-1||r.slice(1,6).some(x=>typeof x!=="string"||!x.trim()))throw Error("Candela non valida");
    const [o,h,l,c,v]=r.slice(1,6).map(Number);
    if(![o,h,l,c,v].every(Number.isFinite)||Math.min(o,h,l,c)<=0||v<0||h<Math.max(o,l,c)||l>Math.min(o,h,c))throw Error("OHLCV non valido");});
 }
 if(await sha256(doc.markets)!==record.sha256)throw Error("Impronta SHA-256 non corrispondente");
 return doc;
}
function market(latest,prior){
 if(ms(latest.date_utc)-ms(prior.date_utc)!==DAY)throw Error("Servono giornate consecutive");
 return ASSETS.map(s=>{
  const rows=latest.markets[s],prev=Number(prior.markets[s][23][4]),close=Number(rows[23][4]),change=100*(close/prev-1);
  if(!Number.isFinite(change))throw Error("Variazione non valida");
  return {symbol:s,close,change,open:Number(rows[0][1]),high:Math.max(...rows.map(r=>Number(r[2]))),low:Math.min(...rows.map(r=>Number(r[3]))),closes:rows.map(r=>Number(r[4]))};
 });
}
return {DAY,H,FIRST,LAST,DEV_END,EVAL_START,ASSETS,day,isDay,ms,dates,validateStatus,summarize,stable,sha256,verifyDay,market};
});
