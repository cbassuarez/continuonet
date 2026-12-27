// node pretrain/round030/listen/check.mjs <loopback-port>
import assert from 'node:assert/strict';
import {readFile,writeFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {replay,checkDecoded,comparePair} from './verify.mjs';

const here=fileURLToPath(new URL('.',import.meta.url)),root=resolve(here,'../../..');
const site=process.env.CONTINUONET_SITE||resolve(root,'../cbassuarez.github.io');
const pup=createRequire(resolve(site,'package.json'))('puppeteer-core');
const port=Number(process.argv[2]);
assert.ok(Number.isInteger(port)&&port>0&&port<=65535);
const origin='http://127.0.0.1:'+port, url=origin+'/labs/continuonet/';
const info=await (await fetch(url+'checkpoint.json',{redirect:'error'})).json();
const load=async p=>JSON.parse(await readFile(p));
const report=await load(resolve(here,'../takes.json'));
const folder=resolve(root,'local/round030/takes-player-'+info.checkpoint.slice(0,12));
const source=await load(resolve(folder,'source.json'));
assert.equal(info.checkpoint,report.checkpoint);
assert.equal(info.checkpoint,source.checkpoint);
assert.equal(info.entry,'reader.chains');
assert.ok(report.memoryPairs?.length>0);
const summary={checkpoint:info.checkpoint,session:info.session,passed:false,cases:{},pairs:[],errors:[]};
const save=()=>writeFile(resolve(here,'results.json'),JSON.stringify(summary,null,2)+'\n');

async function openWorker(url){
  const worker=new Worker(url+'worker.js',{type:'module'});
  let serial=0;
  window.requestReading=config=>new Promise((resolve,reject)=>{
    const id=++serial;
    const timeout=setTimeout(()=>reject(new Error('Worker timeout '+id)),90000);
    worker.onerror=e=>{ clearTimeout(timeout); reject(new Error(e.message)); };
    worker.onmessage=({data})=>{
      if(data.failed){ clearTimeout(timeout); reject(new Error(data.failed)); }
      if(data.id===id){ clearTimeout(timeout); resolve(data.result); }
    };
    worker.postMessage({id,kind:'realize',config});
  });
  const {open}=await import(url+'address.js');
  const {unpack,pack}=await import(url+'take.js');
  window.decodeLink=(hash,native)=>{
    const params=new URLSearchParams(hash),piece=open(params);
    const bytes=params.get('p');
    return {take:unpack(bytes,piece),key:piece.key,instrument:piece.instrument,
      packed:bytes===pack(native)};
  };
}

// Render exactly the strikes of one preceding bass and the measured bass.
// The early stroke cannot contaminate the target through reverb or sample tails.
async function render(url,takes,event,instrument){
  const {Keyboard}=await import(url+'audio.js');
  const sr=44100,origin=takes[0].bass[event-1],start=takes[0].bass[event],stop=takes[0].bass[event+1];
  const gate=Math.round((start-origin)*sr),end=Math.round((stop-origin)*sr);
  const renderOne=async take=>{
    const ctx=new OfflineAudioContext(2,end,sr),board=new Keyboard(ctx,instrument);
    const keys=take.notes.filter(n=>n[1]>=origin&&n[1]<stop);
    await board.load(new Set(keys.map(n=>n[0])),keys.some(n=>n[3]));
    for(const [m,on,off,octave] of keys)board.note(m,on-origin,off-origin,octave);
    const audio=await ctx.startRendering();
    return [audio.getChannelData(0),audio.getChannelData(1)];
  };
  const x=[],y=[];
  for(let i=0;i<3;i++){
    x.push(await renderOne(takes[0]));
    y.push(await renderOne(takes[1]));
  }
  const median=(a,b,c)=>Math.max(Math.min(a,b),Math.min(Math.max(a,b),c));
  const rawPrefix=[0,0,0],power=[0,0],prior=gate-Math.round(.02*sr);
  let peak=0,prefix=0,control=0,diff=0,priorPower=0;
  for(let ch=0;ch<2;ch++)for(let k=0;k<end;k++){
    const a=median(x[0][ch][k],x[1][ch][k],x[2][ch][k]);
    const b=median(y[0][ch][k],y[1][ch][k],y[2][ch][k]);
    const delta=Math.abs(a-b);
    for(let i=0;i<3;i++){
      const u=x[i][ch][k],v=y[i][ch][k];
      control=Math.max(control,Math.abs(a-u),Math.abs(b-v));
      if(k<prior)rawPrefix[i]=Math.max(rawPrefix[i],Math.abs(u-v));
    }
    if(k<prior){prefix=Math.max(prefix,delta);priorPower+=a*a;}
    if(k<gate)continue;
    power[0]+=a*a;power[1]+=b*b;diff+=delta*delta;peak=Math.max(peak,delta);
  }
  const rms=p=>Math.sqrt(p/(2*(end-gate)));
  return {event,instrument,sr,origin,start,stop,peak,prefix,control,rawPrefix,
    prefixRms:Math.sqrt(priorPower/(2*prior)),rms:power.map(rms),differenceRms:rms(diff)};
}

const browser=await pup.launch({headless:true,executablePath:process.env.CHROME_PATH||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--mute-audio','--disable-background-networking']});
try{
  const page=await browser.newPage();
  page.on('pageerror',e=>summary.errors.push(e.message));
  await page.goto(url+'instrument.json');
  await page.evaluate(openWorker,url);
  const run=cfg=>page.evaluate(c=>window.requestReading(c),cfg);
  const cache=new Map();
  async function getArm(id,instrument,pair){
    if(cache.has(id))return cache.get(id);
    assert.match(id,/^[a-zA-Z0-9_-]+$/);
    const data=source.takes[id];
    const {config,take}=data;
    const result=await replay(data,pair,run);
    const reply=await fetch(origin+'/listen/'+id,{redirect:'manual'});
    assert.equal(reply.status,302,id);
    const link=new URL(reply.headers.get('location'),origin);
    assert.equal(link.origin,origin);
    assert.equal(link.pathname,'/labs/continuonet/');
    const saved=await page.evaluate((h,t)=>window.decodeLink(h,t),link.hash.slice(1),take);
    assert.ok(saved.take&&saved.packed,'native schedule differs from saved link '+id);
    assert.equal(saved.instrument,instrument);
    assert.equal(saved.key,config.key);
    const codecError=checkDecoded(take,saved.take);
    assert.ok(codecError<.00250001);
    summary.cases[id]={recall:result.recall,jobs:result.stages.map(({tempo,...r})=>r),
      contacts:take.notes.length,positions:take.bass.length,length:take.length,
      workerErrorSeconds:result.error,codecErrorSeconds:codecError};
    const arm={result,take:saved.take};
    cache.set(id,arm);
    return arm;
  }
  for(const pair of report.memoryPairs){
    const row={...pair,passed:false};
    summary.pairs.push(row);
    try{
      assert.equal(pair.ids.length,2);
      const arms=[];
      for(const id of pair.ids)arms.push(await getArm(id,pair.instrument,pair));
      const decoded=arms.map(r=>r.take);
      row.contacts=comparePair(pair,arms.map(r=>r.result),decoded);
      row.cueSound=await page.evaluate(render,url,decoded,pair.cue,pair.instrument);
      row.targetSound=await page.evaluate(render,url,decoded,pair.event,pair.instrument);
      for(const s of [row.cueSound,row.targetSound]){
        assert.ok(s.rms.every(v=>v>.0001)&&s.prefixRms>.0001,'no sampler signal');
        assert.ok(s.prefix<1e-5&&s.peak>.001&&s.peak>100*s.control,
          'failed sampler contrast at bass '+s.event);
      }
      row.passed=true;
      console.log(pair.name,'lag',pair.lag,'cue peak',row.cueSound.peak,'target peak',row.targetSound.peak);
    }catch(e){
      row.error=String(e.message).slice(0,1600);
      console.error(pair.name,row.error);
    }
    await save();
  }
  summary.passed=summary.pairs.every(p=>p.passed)&&!summary.errors.length;
  await save();
  assert.ok(summary.passed,'See '+resolve(here,'results.json'));
}finally{
  await browser.close();
}
