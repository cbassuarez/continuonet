// Muted, loopback-only comparison. See portable_pedal.py for the native request.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {fileURLToPath} from 'node:url';
import {resolve} from 'node:path';
import {readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';

const root=fileURLToPath(new URL('../../',import.meta.url));
const site=process.env.CONTINUONET_SITE||resolve(root,'../cbassuarez.github.io');
const pup=createRequire(resolve(site,'package.json'))('puppeteer-core');
const local=resolve(root,'local/instrument_practice');
const out=resolve(local,'portable/pedal167');
const read=async path=>JSON.parse(await readFile(path,'utf8'));
const sha=x=>createHash('sha256').update(x).digest('hex');
const native=await read(resolve(out,'native.json'));
const lab='http://127.0.0.1:64846/labs/continuonet/';
const get=async path=>{
  const url=new URL(path,lab);
  assert.ok(url.href.startsWith(lab));
  const response=await fetch(url,{redirect:'error'});
  assert.ok(response.ok,path);
  return Buffer.from(await response.arrayBuffer());
};
async function verify(){
  const info=JSON.parse(await get('checkpoint.json'));
  assert.equal(info.session,native.session);
  assert.equal(info.checkpoint,native.checkpoint);
  assert.ok(info.portable && info.session.startsWith('497ca4ceeb5e'));
}
await verify();
// serve.Handler selects its plain mirrors under /labs/, unlike /debug/.
const manifest={...native.manifest,
  'script.js':'9b535f00cd0174f376c1cebc4ba7ab6b158fff747df142e0e4b086e66dba735d',
  'players.js':'c797bc880c31ae3c8ee558e03e45cb129ce6f1816d71c59112f344dc09ca6903'};
for(const [k,v] of Object.entries(manifest)) assert.equal(sha(await get(k)),v,k);
const script=(await get('script.js')).toString();
assert.ok(!script.includes('workers.dev') && script.includes("return location.href.split('#')[0] + '#' + query;"));

// Share the scheduler observation, complete recorded-key call audit, floating
// stereo room probe, WAV encoder and residual checks. Never start the earlier
// study. The R167 compressor receives two sends from the final hall.
const helpers=await readFile(new URL('./balance_browser.mjs',import.meta.url),'utf8');
const source=helpers.slice(helpers.indexOf('async function render('),helpers.indexOf('async function perform('));
assert.equal(sha(source),'27dd4f0886c44ee55e481b2971296412214c423db93874d807c543b8fa795b84');
assert.equal(source.split('taps!==5').length,2);
const map=JSON.parse(await get('instrument.json')).keys;
const scope={assert,lab,get,sha,map,samples:new Map(),sr:44100,oriented:false,register:true,
  exchange:false,fileOptions:{flag:'wx'},writeFile,resolve,out};
const {render,levels,observe}=new Function(...Object.keys(scope),
  '"use strict";\n'+source.replace('taps!==5','taps!==2')+'\nreturn {render,levels,observe};')(...Object.values(scope));

async function room(page,notes,cut,label) {
  await page.evaluate(()=>{window.renders={};});
  const keys=[...new Set(notes.map(n=>n[0]))].sort((a,b)=>a-b);
  const old=label.startsWith('previous-');
  assert.deepEqual(keys,old?[50,57,62,65]:[50,65,69,74]);
  assert.ok(notes.every(([m,on,off,k])=>on<cut && off<=cut+.0001 && !k));
  const names=old?['D3','A3','D4','F4']:['D3','F4','A4','D5'];
  const voices={mix:await render(page,notes,cut,label,'mix')};
  for(const [i,name] of names.entries())
    voices[name]=await render(page,notes.filter(n=>n[0]===keys[i]),cut,label,name);
  voices.D=await render(page,notes.filter(n=>n[0]%12===2),cut,label,'D');
  const split=await levels(page,cut,names,0);
  // Measure the coherent sum of both Ds as well as each register separately.
  const roles=await levels(page,cut,['D','F4',old?'A3':'A4'],0);
  return {voices,split,roles};
}

async function capture(browser,label,expected,prior) {
  const item={label,cfg:expected.config,url:lab+new URL(prior.item.url).search+new URL(prior.item.url).hash};
  const page=await browser.newPage();
  let fresh;
  try {fresh=await observe(page,item);} finally {await page.close();}
  for(const [key,value] of Object.entries(expected.issued)) assert.deepEqual(fresh.bridge[key],value,key);
  assert.deepEqual(fresh.notes.filter(n=>n[1]<fresh.bass[5]),expected.opening);
  const saved=await browser.newPage();
  try {
    const replay=await observe(saved,item,fresh.link);
    const tick=t=>Math.round(t*200)/200;
    const ordered=fresh.notes.slice().sort((a,b)=>a[1]-b[1]||a[0]-b[0]);
    assert.deepEqual(replay.notes,ordered.map(([m,a,b,k])=>[m,tick(a),tick(b),k]));
    assert.deepEqual(replay.bass,fresh.bass.map(tick));
    assert.equal(replay.length,tick(fresh.length));
    assert.deepEqual(replay.recordings,fresh.recordings);
    for(const [sample,hash] of Object.entries(prior.fresh.recordings))
      assert.equal(sha(await get('samples/'+sample+'.mp3')),hash);
    const current=await room(saved,expected.opening,expected.cut,label);
    const previous=await room(saved,prior.notes,prior.cut,'previous-'+label);
    return {label,manifest,session:native.session,checkpoint:native.checkpoint,reference:native.reference,
      helperSHA256:sha(source),item,fresh,replay,current,previous};
  } finally {await saved.close();}
}

const browser=await pup.launch({headless:true,pipe:true,executablePath:process.env.CHROME_PATH||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--mute-audio','--disable-background-networking','--disable-extensions',
    '--proxy-server=http://127.0.0.1:1','--proxy-bypass-list=127.0.0.1',
    '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1']});
try {
  for(const [label,expected] of Object.entries(native.readings)) {
    const prior=await read(resolve(local,'balance/register/65445',label+'.json'));
    assert.equal(prior.session,native.reference);
    assert.equal(prior.fresh.bridge.sha256,expected.reference);
    assert.deepEqual(prior.config,expected.config);
    assert.deepEqual(prior.notes,prior.fresh.notes.filter(n=>n[1]<prior.cut));
    for(const k of ['instrument.json','samples/room.flac']) assert.equal(prior.manifest[k],native.manifest[k]);
    const path=resolve(out,label+'.json');
    let r=await read(path).catch(e=>{if(e.code!=='ENOENT') throw e;});
    if(!r) {
      r=await capture(browser,label,expected,prior);
      await verify();
      await writeFile(path,JSON.stringify(r)+'\n',{flag:'wx'});
    }
    assert.equal(r.session,native.session);
    assert.equal(r.fresh.bridge.sha256,expected.issued.sha256);
    for(const {voices} of [r.current,r.previous])
      assert.equal(sha(await readFile(resolve(out,voices.mix.file))),voices.mix.sha256);
    console.log(label,'done',r.fresh.notes.length,r.replay.notes.length,r.current.voices.mix.file);
  }
  await verify();
} finally {await browser.close();}
process.exit(0);
