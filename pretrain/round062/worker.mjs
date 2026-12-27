// Replay the raw, unedited requests via the same worker as the score. Each request goes to its original checkpoint.
import {readFile,writeFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
import {resolve,basename} from 'node:path';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
const root=fileURLToPath(new URL('../../',import.meta.url));
const site=process.env.CONTINUONET_SITE || resolve(root,'../cbassuarez.github.io');
const pup=createRequire(resolve(site,'package.json'))('puppeteer-core');
const url='http://127.0.0.1:'+Number(process.argv[2]??8810)+'/labs/continuonet/';
const info=await (await fetch(url+'checkpoint.json')).json();
const dir=process.argv[3]||fileURLToPath(new URL('.',import.meta.url));
const report=JSON.parse(await readFile(resolve(dir,'takes.json')));
const path=resolve(root,'local',basename(resolve(dir)),'takes-player-'+info.checkpoint.slice(0,12));
const source=JSON.parse(await readFile(resolve(path,'source.json')));
assert.equal(info.checkpoint,source.checkpoint);
assert.equal(info.checkpoint,report.checkpoint);
const cases=Object.keys(source.takes).filter(id=>!report.cases[id].fixed);
const previous='http://127.0.0.1:'+Number(process.argv[4]??8809)+'/labs/continuonet/';
const old=await (await fetch(previous+'checkpoint.json')).json();
const pin=JSON.parse(await readFile(resolve(dir,'../round061/routes.json')));
assert.deepEqual(old,pin.info);
const version=basename(resolve(dir));
assert.equal(cases.length,report.workerCount??({round026:26,round025:10})[version]);
const browser=await pup.launch({headless:true,executablePath:process.env.CHROME_PATH ||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--mute-audio','--disable-background-networking']});
const results={previous:old.checkpoint,priorSession:old.session,checkpoint:info.checkpoint,session:info.session,cases:{}};
try {
  async function player(url){
  const page=await browser.newPage();
  await page.goto(url+'instrument.json');
  await page.evaluate(async url=>{
    const worker=new Worker(url+'worker.js',{type:'module'});
    let next=0;
    window.submit=config=>new Promise((resolve,reject)=>{
      const id=++next;
      worker.onmessage=({data})=>{
        if(data.failed)reject(new Error(data.failed));
        if(data.id===id)resolve(data.result);
      };
      worker.onerror=e=>reject(new Error(e.message));
      worker.postMessage({id,kind:'realize',config});
    });
  },url);
  return page;
  }
  const page=await player(url),prior=await player(previous);
  const priorCases=JSON.parse(await readFile(resolve(dir,'before.json')));
  assert.equal(priorCases.checkpoint,old.checkpoint);
  const control=source.takes['source-r062-through'].config;
  const earlier=await prior.evaluate(c=>submit(c),control);
  assert.equal(earlier.sha256,priorCases.cases["source-r062-through"].sha256);
  results.control=earlier.sha256;
  const bad={...control,stroke:{mode:'wave',event:true,count:4}};
  const invalid=await page.evaluate(c=>submit(c),bad);
  assert.match(invalid.error,/Invalid roll span/);
  results.invalid=invalid.error;
  const denied=await page.evaluate(c=>submit(c),{...control,ending:'unknown'});
  assert.match(denied.error,/Unknown ending/);
  results.invalidEnding=denied.error;
  for(const id of cases){
    const {config,take}=source.takes[id];
    const previous=await prior.evaluate(c=>submit(c),config);
    assert.equal(previous.sha256,priorCases.cases[id].sha256,id);
    if(!['source-r062-circle','source-r062-binding'].includes(id))assert.notEqual(previous.sha256,report.cases[id].sha256,id);
    else assert.equal(previous.sha256,report.cases[id].sha256,id);
    const archive=info.checkpoint;
    assert.equal(report.cases[id].archive,archive);
    const r=await page.evaluate(c=>submit(c),config);
    assert.ok(!r.error,r.error);
    assert.equal(r.seed,config.seed,id);
    assert.equal(r.sha256,report.cases[id].sha256,id);
    assert.equal(r.notes.length,take.notes.length,id);
    assert.equal(r.bass.length,take.bass.length,id);
    const same=(a,b)=>assert.ok(Math.abs(a-b)<1e-8,id+' '+a+' '+b);
    r.bass.forEach((x,i)=>same(x,take.bass[i]));
    r.notes.forEach(([m,on,off,o],i)=>{
      const n=take.notes[i];
      assert.equal(n[0],m);assert.equal(n[3],o);
      same(n[1],on);same(n[2],off);
    });
    results.cases[id]={archive,seed:r.seed,notes:r.notes.length,midi:r.sha256,prior:previous.sha256};
    console.log(id,r.sha256.slice(0,12));
  }
  await writeFile(resolve(dir,'worker.json'),JSON.stringify(results,null,2)+'\n');
} finally {await browser.close();}
