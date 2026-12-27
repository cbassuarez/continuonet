// Compare raw worker requests, clipped hand bodies, decoded links and real playback.
import assert from 'node:assert/strict';
import {readFile,writeFile} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
import {createRequire} from 'node:module';
import {resolve} from 'node:path';
const dir=fileURLToPath(new URL('.',import.meta.url)),root=resolve(dir,'../..');
const site=process.env.CONTINUONET_SITE||resolve(root,'../cbassuarez.github.io');
const pup=createRequire(resolve(site,'package.json'))('puppeteer-core');
const origin='http://127.0.0.1:'+Number(process.argv[2]||8781);
const url=origin+'/labs/continuonet/';
const info=await (await fetch(url+'checkpoint.json')).json();
const id=info.checkpoint.slice(0,12);
const load=async path=>JSON.parse(await readFile(resolve(dir,path)));
const test=await load('streamtests/'+id+'.json'),report=await load('takes.json');
const art=await load('../../local/round031/takes-player-'+id+'/source.json');
for(const hash of [test.pins.checkpoint,report.checkpoint,art.checkpoint])assert.equal(hash,info.checkpoint);
assert.equal(info.entry,'reader.chains');
assert.equal(info.transportBridge,test.pins.adapter);
const browser=await pup.launch({headless:true,executablePath:process.env.CHROME_PATH||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--mute-audio','--disable-background-networking']});
const results={session:info.session,checkpoint:info.checkpoint,cuts:{},examples:{},errors:[]};
const guard=page=>page.on('pageerror',e=>results.errors.push(e.message));
try{
  const page=await browser.newPage();
  guard(page);
  await page.goto(url+'instrument.json');
  await page.evaluate(url=>{
    const worker=new Worker(url+'worker.js',{type:'module'});
    let serial=0;
    window.submit=config=>new Promise((resolve,reject)=>{
      const id=++serial;
      worker.onerror=e=>reject(new Error(e.message));
      worker.onmessage=({data:r})=>{
        if(r.failed||r.result?.error)reject(new Error(r.failed||r.result.error));
        if(r.id===id)resolve(r.result);
      };
      worker.postMessage({id,kind:'realize',config});
    });
  },url);
  const play=config=>page.evaluate(c=>submit(c),config);
  const prior=(await play({...test.config,continuation:{keep:1}})).join29.after;
  for(const r of test.rows){
    if(!['raw','rest','solo','other-rest'].includes(r.kind))continue;
    const config={...test.config,continuation:{keep:r.keep,after:r.prior?prior:null}};
    if(r.kind==='solo')config.hands=[[2,0,1,'solo']];
    if(r.kind==='rest')config.silent=[2];
    if(r.kind==='other-rest')continue;
    if(r.name==='organ')config.instrument='organ';
    const plain=await play(config);
    const played=await play({...config,pince:r.request==='ranked'?{}:{event:2}});
    assert.equal(played.sha256,r.full,r.name);
    assert.equal(plain.join29.after.digest,r.plain_digest,r.name);
    assert.equal(played.join29.after.digest,r.retained,r.name);
    if(!r.claim)assert.deepEqual(played.notes,plain.notes,r.name);
    const keys=played.notes.filter(n=>n[1]>=played.bass[2]&&n[0]<=50&&n[1]<played.bass[3]
       &&(r.keep===null||n[1]<played.bass[r.keep]-.01)).map(n=>n[0]);
    assert.deepEqual(keys,r.last_left.map(n=>n[2]));
    results.cuts[r.name]={source:played.sha256,hand:r.retained,keys};
  }
  for(const pair of report.bassPairs)for(const name of pair.ids){
    const {config,take}=art.takes[name];
    const result=await play(config);
    assert.equal(result.sha256,report.cases[name].sha256);
    assert.equal(result.notes.length,take.notes.length);
    const error=Math.max(...result.notes.flatMap((n,i)=>n.map((v,j)=>Math.abs(v-take.notes[i][j]))));
    assert.ok(error<1e-8);
    const view=await browser.newPage();
    guard(view);
    await view.goto(origin+'/listen/'+name);
    await view.waitForFunction(()=>document.querySelector('#taking')?.textContent.includes('shared this take')&&
        !document.documentElement.classList.contains('loading'));
    assert.equal(await view.$('#r22,#checkpoint,#local'),null);
    await view.evaluate(async ()=>{
      const {Keyboard,Performance}=await import('./audio.js');
      const note=Keyboard.prototype.note,add=Performance.prototype.add;
      window.hits=[];
      Performance.prototype.add=function(...args){window.music=this;return add.apply(this,args);};
      Keyboard.prototype.note=function(m,on,off,rank,...args){
        hits.push([m,on-music.start,off-music.start,rank]);
        return note.call(this,m,on,off,rank,...args);
      };
    });
    await view.click('#play');
    const moments=[];
    for(const i of [2,3,4]){
      await view.waitForFunction(i=>window.music?.shown===i&&document.querySelector('[data-sounding="'+i+'"]')&&
        document.querySelector('#keys-struck [data-key]'),{timeout:20000},i);
      moments.push(await view.evaluate(i=>music.bass[i][0],i));
    }
    const keys=await view.evaluate(()=>hits.filter(([m,t])=>m<=51&&t>=music.bass[2][0]-.001&&t<music.bass[3][0]-.001));
    assert.deepEqual(keys.map(n=>n[0]),name.endsWith('-pince')?[51,50,51]:[51]);
    const expected=take.notes.filter(([m,t])=>m<=51&&t>=take.bass[2]&&t<take.bass[3]);
    for(const [i,k] of keys.entries())for(const j of [1,2])assert.ok(Math.abs(k[j]-expected[i][j])<=.002501);
    await view.click('#stop');
    await view.close();
    results.examples[name]={source:result.sha256,hand:result.join29.after.digest,error,moments,keys};
    console.log(name,keys,moments);
  }
  assert.deepEqual(results.errors,[]);
  await writeFile(resolve(dir,'browser.json'),JSON.stringify(results,null,2)+'\n');
}finally{await browser.close();}
