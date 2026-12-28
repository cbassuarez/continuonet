// Play the compact transfer panel through the mounted worker at fixed seed.
// The regular page with real Keyboard.note is tested separately in plain_pedal.mjs.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {fileURLToPath} from 'node:url';
import {resolve} from 'node:path';
import {mkdir,readFile,writeFile} from 'node:fs/promises';

const root=fileURLToPath(new URL('../../',import.meta.url));
const site=process.env.CONTINUONET_SITE || resolve(root,'../cbassuarez.github.io');
const puppeteer=createRequire(resolve(site,'package.json'))('puppeteer-core');
const port=Number(process.argv[2] || 8853);
assert.ok(Number.isInteger(port) && port>=8850 && port<=8859);
const lab='http://127.0.0.1:'+port+'/labs/continuonet/';
const info=await (await fetch(lab+'checkpoint.json')).json();
assert.ok(info.practice && info.pedalPrior);
const transfer=JSON.parse(await readFile(resolve(root,'pretrain/instrument_practice/pedal_transfer.json'),'utf8'));
const cases=transfer.cases.filter(r=>r.key==='C' && r.instrument==='harpsichord');
assert.equal(cases.length,15);
const browser=await puppeteer.launch({headless:true,pipe:true,executablePath:process.env.CHROME_PATH||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--mute-audio','--disable-background-networking','--disable-extensions']});
try {
  const page=await browser.newPage();
  const errors=[];
  page.on('pageerror',error=>errors.push(String(error)));
  // Avoid starting a second full application. Load only the worker and the public modules.
  await page.goto(lab+'checkpoint.json');
  const results=await page.evaluate(async({cases,base})=>{
    const {Performance}=await import('./audio.js');
    const {pack,unpack,last,heard}=await import('./take.js');
    const {open}=await import('./address.js');
    const worker=new Worker('./worker.js',{type:'module'});
    const rows=[];
    try {
      for(const [id,{text,meter,key,instrument,fig}] of cases.entries()) {
        const piece=open(new URLSearchParams({b:text,m:meter,k:key,n:1,i:instrument,s:71102,g:'air',q:58}));
        const config={...base,key,text,meter:meter==='6/8'?meter:Number(meter[0]),instrument};
        const trial=await new Promise((resolve,reject)=>{
          const timer=setTimeout(()=>reject(Error('Worker timed out')),90000);
          worker.onerror=e=>reject(Error(e.message));
          worker.onmessage=({data})=>{
            if(data.failed) reject(Error(data.failed));
            if(data.id!==id) return;
            clearTimeout(timer);
            if(data.result?.error) reject(Error(data.result.error));
            else resolve(data.result);
          };
          worker.postMessage({id,config});
        });
        const player={notes:[],bass:[],rounds:[],tick(){}};
        Performance.prototype.add.call(player,trial,{count:piece.notes.length,rounds:1,last:true});
        const saved=unpack(pack(last(heard(player,false),1)),piece);
        const expected=trial.notes.toSorted((a,b)=>a[1]-b[1]||a[0]-b[0]);
        const same=saved?.notes.length===expected.length && expected.every(([m,on,off,k],i)=>{
          const [p,a,b,l]=saved.notes[i];
          return p===m && Math.round(on*200)/200===a && Math.round(off*200)/200===b && k===l;
        });
        rows.push({key,meter,fig,sha:trial.sha256,seed:trial.seed,same,bass:saved?.bass.length,
          written:piece.notes.length,closed:player.closed,attacks:trial.notes.length});
      }
    } finally {
      worker.terminate();
    }
    return rows;
  },{cases,base:transfer.base});
  for(const [i,r] of results.entries()){
    assert.equal(r.seed,transfer.seed);
    assert.equal(r.sha,cases[i].sha,JSON.stringify(r));
    assert.ok(r.closed && r.same && r.written===r.bass,JSON.stringify(r));
  }
  assert.deepEqual(errors,[]);
  const dest=resolve(root,'local/instrument_practice',info.session.slice(0,12));
  await mkdir(dest,{recursive:true});
  await writeFile(resolve(dest,'pedal-meter.json'),JSON.stringify({session:info.session,results,errors},null,2)+'\n');
  console.log(dest,results.length,'worker readings matched native MIDI and saved takes');
} finally {
  await browser.close();
}
