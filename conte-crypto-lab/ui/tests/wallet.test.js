const {test}=require('node:test');
const assert=require('node:assert/strict');
const W=require('../wallet-core.js');
function fixture(){return {app:'Crypto Conte',state:{challenge:{active:true,initialCapital:200,baseline:{positions:[{id:'bitcoin',symbol:'BTC',qty:0.001,avg:50000,account:'base'},{id:'ethereum',symbol:'ETH',qty:0.025,avg:2000,account:'base'}],cash:{base:90,test:10},ownDeposits:200,rewardDeposits:0,withdrawals:0}},ops:[]}};}
function op(type,props={}){return {id:'o1',type,account:'base',amount:10,date:'2026-12-10T12:00:00Z',...props}}
test('same key used by current wallet on stable domain',()=>assert.equal(W.KEY,'crypto-conte-wallet-local-v1'));
test('two fictional positions, correct EUR cost and cash',()=>{const s=W.replay(fixture());assert.equal(s.positions.length,2);assert.equal(s.cash.base+s.cash.test,100);assert.equal(s.positions.reduce((x,p)=>x+p.qty*p.avg,0),100)});
test('reads existing data without modifying original',()=>{let b=fixture();b.state.ops=[op('SELL',{symbol:'ETH',assetId:'ethereum',qty:0.005,amount:10.4,fee:0.1})];const saved=JSON.stringify(b);const s=W.replay(b);assert.equal(JSON.stringify(b),saved);assert.equal(s.positions.find(p=>p.symbol==='ETH').qty,0.02);assert.ok(Math.abs(s.realized-0.3)<1e-8);assert.ok(Math.abs(s.cash.base-100.3)<1e-8);assert.equal(s.sales.length,1)});
test('replays purchase fees using original accounting',()=>{let b=fixture();b.state.ops=[op('BUY',{symbol:'ETH',assetId:'ethereum',qty:0.005,amount:10,fee:0.2})];const s=W.replay(b);assert.ok(Math.abs(s.positions.find(p=>p.symbol==='ETH').avg-60.2/0.03)<1e-8);assert.ok(Math.abs(s.cash.base-79.8)<1e-8)});
test('invalid format not migrated',()=>assert.throws(()=>W.replay({app:'other'})));
test('oversell rejected',()=>{let b=fixture();b.state.ops=[op('SELL',{symbol:'ETH',assetId:'ethereum',qty:0.03,amount:60,fee:0.1})];assert.throws(()=>W.replay(b),/Vendita senza/)});
test('negative cash rejected',()=>{let b=fixture();b.state.ops=[op('WITHDRAW',{amount:200})];assert.throws(()=>W.replay(b),/Liquidità negativa/)});
test('duplicates rejected',()=>{let b=fixture();b.state.ops=[op('DEPOSIT_PERSONAL'),op('DEPOSIT_PERSONAL')];assert.throws(()=>W.replay(b),/duplicata/)});
test('capital flows preserved',()=>{let b=fixture();b.state.ops=[op('DEPOSIT_PERSONAL',{id:'1'}),op('DEPOSIT_REWARD',{id:'2'}),op('WITHDRAW',{id:'3'}),op('TRANSFER',{id:'4',toAccount:'test'})];const s=W.replay(b);assert.equal(s.own,210);assert.equal(s.reward,10);assert.equal(s.withdraw,10);assert.equal(s.cash.base,90);assert.equal(s.cash.test,20)});
