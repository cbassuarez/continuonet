// Exercise the release configuration, address, scheduler and take packing.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
const {instrument,seed,modules,readings}=JSON.parse(readFileSync(0,'utf8'));
const site=pathToFileURL(resolve(process.env.CONTINUONET_SITE||'../cbassuarez.github.io','public/labs/continuonet')+'/');
const urls=new Map();
function load(name) {
  if(urls.has(name))return urls.get(name);
  if(!modules[name])return new URL(name,site).href;
  const s=modules[name].replace(/from '\.\/([^']+)'/g,(_,key)=>"from '"+load(key)+"'");
  const url='data:text/javascript;base64,'+Buffer.from(s).toString('base64');
  urls.set(name,url);
  return url;
}
const use=name=>import(load(name+'.js'));
const {PRESETS}=await use('presets');
const {open,address}=await use('address');
const {forPlayer}=await use('music');
const {characterOf,REGIONS}=await use('character');
const {formOf}=await use('form');
const {Performance}=await use('audio');
const {body,pack,unpack,heard,last}=await use('take');
const script=modules['script.js'], start=script.indexOf('function configuration(');
assert.ok(start>0);
const make=new Function('forPlayer','characterOf','REGIONS','formOf',
  script.slice(start,script.indexOf('\n}',start)+2)+'\nreturn configuration;');
const config=make(forPlayer,characterOf,REGIONS,formOf);
const result={};
for(const p of Object.values(PRESETS).flat()){
  const params=new URLSearchParams({k:p.k,m:p.m,n:p.n??0,s:seed,b:p.b,g:p.g,i:instrument});
  for(const k of ['r','f','q'])if(p[k])params.set(k,p[k]);
  const of=open(address(open(params)));
  const rounds=of.passes||1;
  const cfg=config({of,seed,passes:rounds});
  assert.equal(cfg.instrument,instrument);
  assert.equal(Boolean(cfg.form),Boolean(p.form));
  if(!readings){result[p.name]=cfg;continue;}
  const r=readings[p.name];if(!r)continue;
  const perf={notes:[],bass:[],rounds:[],tick(){}};
  Performance.prototype.add.call(perf,r,{count:body(of),rounds,last:true});
  assert.equal(perf.rounds.length,rounds,p.name);
  assert.ok(perf.closed);
  assert.equal(perf.notes.length,r.notes.length);
  const take=last(heard(perf,false),rounds);
  const encoded=pack(take);
  const replay=unpack(encoded,open(address(of)));
  assert.ok(replay,p.name);
  const toGrid=t=>Math.round(t*200)/200;
  assert.deepEqual(replay.bass,take.bass.map(toGrid),p.name);
  assert.deepEqual(replay.notes,[...take.notes].sort((a,b)=>a[1]-b[1]||a[0]-b[0])
    .map(([m,a,b,k])=>[m,toGrid(a),toGrid(b),+k]),p.name);
  result[p.name]={rounds,keys:replay.notes.length,bass:replay.bass.length,encoded:encoded.length};
}
process.stdout.write(JSON.stringify(result));
