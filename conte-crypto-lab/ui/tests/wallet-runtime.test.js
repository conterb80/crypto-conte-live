const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const W=require('../wallet-core.js');
const wallet=fs.readFileSync(require.resolve('../wallet.js'),'utf8');
const fake={app:'Crypto Conte',state:{challenge:{active:true,name:'Fixture sintetica',initialCapital:200,baseline:{positions:[{id:'bitcoin',symbol:'BTC',qty:.001,avg:50000,account:'base'},{id:'ethereum',symbol:'ETH',qty:.025,avg:2000,account:'base'}],cash:{base:90,test:10},ownDeposits:200,rewardDeposits:0,withdrawals:0}},ops:[]}};
function harness(host,stored=JSON.stringify({backup:fake,prices:{}})){
 const reads=[],writes=[],network=[],map=new Map();
 function node(id){if(!map.has(id))map.set(id,{innerHTML:'',textContent:id==='w-status'?'Nessun registro aperto.':'',hidden:false,disabled:false,querySelectorAll:()=>[],querySelector:()=>null,replaceChildren(){this.innerHTML=''},insertAdjacentHTML(_,s){this.innerHTML+=s},click(){this.onclick?.()}});return map.get(id)}
 const ctx={window:{WalletCore:W,addEventListener(){}},location:{hostname:host},document:{hidden:true,getElementById:node,querySelector:()=>node('nav-wallet'),addEventListener(){}},localStorage:{getItem:k=>{reads.push(k);return k===W.KEY?stored:null},setItem:(k,v)=>writes.push({k,v})},fetch:u=>{network.push(u);throw Error('Network forbidden in test')},setTimeout(){},setInterval(){},console,Date,JSON,Number,Array,Object,Map,Set,Math,URL,Blob};
 vm.runInNewContext(wallet,ctx);
 return {reads,writes,network,node};
}
test('same installed stable origin reads existing synthetic positions and never migrates or rewrites ledger',()=>{const h=harness('crypto-conte-2-0-laboratorio.vercel.app');assert.ok(h.reads.includes(W.KEY));assert.match(h.node('w-status').innerHTML,/2 posizioni/);assert.match(h.node('w-positions').innerHTML,/BTC/);assert.match(h.node('w-positions').innerHTML,/ETH/);assert.equal(h.writes.length,0);assert.equal(h.network.length,0)});
test('other verified production alias reads own origin storage',()=>{const h=harness('crypto-conte-2-0-laboratorio-conterb80-8649.vercel.app');assert.ok(h.reads.includes(W.KEY));assert.match(h.node('w-status').innerHTML,/2 posizioni/);assert.equal(h.writes.length,0)});
test('missing local wallet stays empty; backup can be imported deliberately',()=>{const h=harness('crypto-conte-2-0-laboratorio.vercel.app',null);assert.match(h.node('w-status').textContent,/Nessun registro locale/);assert.equal(h.writes.length,0)});
test('damaged local wallet preserved, error explicit',()=>{const h=harness('crypto-conte-2-0-laboratorio.vercel.app','not-json');assert.match(h.node('w-status').textContent,/non leggibile/);assert.equal(h.writes.length,0)});
test('non-production demo never reads or writes portfolio storage or calls market API',()=>{const h=harness('preview.vercel.app');assert.equal(h.reads.length,0);h.node('w-demo').click();assert.match(h.node('w-status').innerHTML,/ESEMPIO FITTIZIO/);assert.match(h.node('w-positions').innerHTML,/Storico 24 ore EUR/);assert.match(h.node('w-ledger').innerHTML,/Vendite e risultato realizzato/);assert.equal(h.writes.length,0);assert.equal(h.network.length,0);h.node('w-reset-demo').click();assert.equal(h.node('w-summary').innerHTML,'')});
