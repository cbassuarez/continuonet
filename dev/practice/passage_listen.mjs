// Observe ordinary Play on a muted, local practice page.
// node dev/practice/passage_listen.mjs 8853 passage_r115.json
// node dev/practice/passage_listen.mjs 8853 passage_r115.json --only-changing-71128
// node dev/practice/passage_listen.mjs 8854 passage_practice4.json
// node dev/practice/passage_listen.mjs 8855 passage_practice6.json
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {fileURLToPath} from 'node:url';
import {resolve} from 'node:path';
import {mkdir,readdir,readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';

const root=fileURLToPath(new URL('../../',import.meta.url));
const local=resolve(root,'local/instrument_practice');
const site=process.env.CONTINUONET_SITE || resolve(root,'../cbassuarez.github.io');
const pup=createRequire(resolve(site,'package.json'))('puppeteer-core');
const port=Number(process.argv[2] || 8853), audit=process.argv[3] || 'passage_r115.json';
assert.ok(port>=8853 && port<=8859 && /^passage_[a-zA-Z0-9_-]+\.json$/.test(audit));
const lab='http://127.0.0.1:'+port+'/labs/continuonet/';
const onlyChanging=process.argv[4]==='--only-changing-71128';
const missing=process.argv[4]==='--missing';
const opening=process.argv[4]==='--opening';
assert.ok(process.argv.length<=4 || ((missing||onlyChanging||opening) && process.argv.length===5),'Unknown options');
const cases=onlyChanging?[['changing',1,71128]]:[['pedal',1],['pedal',.75],['changing',1]];
if(port===8855 && !onlyChanging) cases.push(['changing',1,71128],['pedal',.5]);
if(port>=8856 && !onlyChanging) cases.splice(0,cases.length,
  ['pedal',.5],['pedal',1],['pedal',.25],['pedal',.75],['changing',1,71128]);
if(port===8858 && !onlyChanging) cases.splice(0,cases.length,
  ['pedal',.5],['leonarda',.5],['leonarda',1],['leonarda',.25],['leonarda',.75],
  ['strozzi',1],['pedal',1]);
if(opening) cases.splice(0,cases.length,['pedal',.5]);
const fileOptions={flag:onlyChanging||missing?'wx':'w'};
const sha=data=>createHash('sha256').update(data).digest('hex');
const file=await readFile(resolve(local,audit));
const native=JSON.parse(file);
const reference=JSON.parse(await readFile(resolve(local,'efc26d6fb775/pedal.json'),'utf8'));
const original=new URLSearchParams(new URL(reference.presets.harpsichord.url).hash.slice(1));
assert.ok(original.get('b').startsWith('D3*4 | '.repeat(5)+'C3*2 '));
const get=async path=>{
  const response=await fetch(lab+path,{redirect:'error'});
  assert.ok(response.ok,path);
  return Buffer.from(await response.arrayBuffer());
};
const info=JSON.parse(await get('checkpoint.json'));
assert.ok(info.practice && /^[a-f0-9]{64}$/.test(info.session));
assert.equal(info.checkpoint,native.checkpoint);
const out=resolve(local,info.session.slice(0,12));
await mkdir(out,{recursive:true});
if (missing) {
  const pending=[];
  const files=new Set(await readdir(out));
  for (const r of native.runs) {
    const {name,spec:{seed,florid}}=r;
    const key='passage-'+name+'-'+(florid*100)+(seed===71111?'':'-'+seed);
    if (!files.has(key+'.json')) {pending.push([name,florid,seed]);continue;}
    const saved=JSON.parse(await readFile(resolve(out,key+'.json'),'utf8'));
    assert.equal(saved.session,info.session);
    assert.equal(saved.bridge.sha256,r.sha256);
    assert.equal(sha(await readFile(resolve(out,key+'.wav'))),saved.voice.sha256);
  }
  cases.splice(0,cases.length,...pending);
}
const worker=await get('worker.js');
assert.ok(worker.toString().includes('bridge.realize(JSON.stringify(data.config))'));
const manifest={worker:sha(worker),bridge:sha(await get('bridge.py')),audio:sha(await get('audio.js')),
  instrument:sha(await get('instrument.json')),audit,auditSHA256:sha(file)};

// Recreate only the verified opening strikes in the mounted harpsichord.
// Allow releases to ring into the stock room. Do not normalize or add fades.
async function render(page,notes,cut,label) {
  const sr=44100;
  const length=Math.max(cut,...notes.map(n=>n[2]))+1.6;
  const {data,peak}=await page.evaluate(async({notes,length,sr})=>{
    const {Keyboard}=await import('./audio.js');
    const context=new OfflineAudioContext(2,Math.ceil(length*sr),sr);
    const board=new Keyboard(context,'harpsichord');
    await board.load(new Set(notes.map(n=>n[0])),notes.some(n=>n[3]));
    const bus=context.createGain();
    bus.connect(board.input);
    for(const n of notes) board.note(...n,bus);
    const audio=await context.startRendering();
    const pcm=new Int16Array(2*audio.length);
    let peak=0;
    for(let channel=0;channel<2;channel++){
      const samples=audio.getChannelData(channel);
      for(let i=0;i<audio.length;i++){
        peak=Math.max(peak,Math.abs(samples[i]));
        pcm[2*i+channel]=Math.round(samples[i]*32767);
      }
    }
    const bytes=new Uint8Array(pcm.buffer);
    let binary='';
    for(let i=0;i<bytes.length;i+=16384)
      binary+=String.fromCharCode(...bytes.subarray(i,i+16384));
    return {data:btoa(binary),peak};
  },{notes,length,sr});
  assert.ok(peak>.001 && peak<1,peak);
  const audio=Buffer.from(data,'base64'), header=Buffer.alloc(44);
  header.write('RIFF');header.writeUInt32LE(audio.length+36,4);header.write('WAVEfmt ',8);
  header.writeUInt32LE(16,16);header.writeUInt16LE(1,20);header.writeUInt16LE(2,22);
  header.writeUInt32LE(sr,24);header.writeUInt32LE(sr*4,28);header.writeUInt16LE(4,32);
  header.writeUInt16LE(16,34);header.write('data',36);header.writeUInt32LE(audio.length,40);
  const wav=Buffer.concat([header,audio]);
  await writeFile(resolve(out,label+'.wav'),wav,fileOptions);
  return {peak,sha256:sha(wav),sr,seconds:audio.length/(sr*4),openingEnd:cut};
}

async function observe(page,name,level,seed=71111) {
  const ref=native.runs.find(r=>r.name===name && r.spec.seed===seed && r.spec.florid===level);
  assert.ok(ref?.contacts && ref.sha256,JSON.stringify({audit,name,level}));
  const label='passage-'+name+'-'+(level*100)+(seed===71111?'':'-'+seed);
  if(onlyChanging) assert.ok(!(await readdir(out)).some(name=>name.startsWith(label+'.')),
    'Preserve the previously captured comparison');
  const params=new URLSearchParams(original);
  const b=name==='pedal'?original.get('b'):ref.spec.text;
  for(const [key,value] of Object.entries({k:ref.spec.key,b,s:seed,q:ref.spec.bpm,
    e:level,c:ref.spec.closing,t:ref.spec.timing})) params.set(key,value);
  const url=lab+'?seed='+seed+'#'+params;
  const errors=[],blocked=[];
  // The browser has a closed proxy outside loopback. Pausing requests in
  // Puppeteer would also pause the worker's own local WASM downloads.
  page.on('request',request=>{
    const target=new URL(request.url());
    if(target.origin!==new URL(lab).origin && !['blob:','data:'].includes(target.protocol))
      blocked.push(target.origin);
  });
  page.on('pageerror',error=>{errors.push(String(error));console.error(String(error));});
  page.on('console',message=>{if(['error','warning'].includes(message.type())) console.warn(message.text().slice(0,220));});
  page.on('requestfailed',request=>console.warn(request.url().slice(0,155),request.failure()?.errorText));
  await page.setViewport({width:1440,height:900});
  // The player can prepare the first reading before the button is clicked.
  await page.evaluateOnNewDocument(()=>{
    window.requests=[];
    const send=Worker.prototype.postMessage;
    Worker.prototype.postMessage=function(message,...args){
      if(message.config){
        const row={id:message.id,config:structuredClone(message.config)};
        requests.push(row);
        const listen=({data})=>{
          if(data.id===row.id){
            row.result=structuredClone(data.result);
            this.removeEventListener('message',listen);
          }
        };
        this.addEventListener('message',listen);
      }
      return send.call(this,message,...args);
    };
  });
  await page.goto(url,{timeout:90000});
  console.log(label,'opened',await page.title());
  try {
    await page.waitForSelector('html:not(.loading) #preset',{timeout:45000});
  } catch(error) {
    console.log(await page.evaluate(()=>({classes:document.documentElement.className,
      text:document.body.innerText.slice(-350),last:performance.getEntriesByType('resource').slice(-10).map(r=>r.name)})));
    throw error;
  }
  assert.equal(await page.$eval('#instrument',el=>el.value),'harpsichord');
  assert.equal(await page.$eval('#florid',el=>Number(el.value)),level);
  await page.evaluate(async()=>{
    const {Performance,Keyboard}=await import('./audio.js');
    const add=Performance.prototype.add,note=Keyboard.prototype.note;
    window.strikes=[];
    Keyboard.prototype.note=function(m,a,b,k,...rest){
      if(window.player && this===player.instrument)
        strikes.push([m,a-player.start,b-player.start,k]);
      return note.call(this,m,a,b,k,...rest);
    };
    Performance.prototype.add=function(r,...args){
      window.player=this;
      const ret=add.call(this,r,...args);
      window.reading={bridge:structuredClone(r),notes:structuredClone(this.notes),
        bass:this.bass.map(b=>b[0]),length:this.length,closed:this.closed};
      return ret;
    };
  });
  await page.click('#play');
  console.log(label,'play');
  try {
    await page.waitForFunction(()=>window.reading || requests.some(r=>r.result?.error),{timeout:90000});
  } catch(error) {
    console.log(await page.evaluate(()=>({requests:requests.map(r=>[r.id,r.config.florid,r.result?.sha256,r.result?.error]),
      footer:document.querySelector('#local-error')?.textContent,text:document.body.innerText.slice(-400)})));
    throw error;
  }
  const r=await page.evaluate(()=>({...window.reading,requests:window.requests}));
  assert.ok(r.bridge,JSON.stringify(r.requests.map(x=>x.result?.error)));
  const request=r.requests.find(x=>x.result?.sha256===r.bridge.sha256);
  assert.ok(request);
  assert.equal(request.config.florid,level);
  assert.equal(request.config.seed,seed);
  assert.deepEqual(request.config,ref.spec);
  assert.equal(r.bridge.seed,ref.played);
  assert.equal(r.bridge.sha256,ref.sha256,JSON.stringify(request.config));
  assert.equal(r.notes.length,ref.contacts.length);
  assert.ok(r.closed && r.bass.length===ref.score.length);
  assert.equal(new URLSearchParams(new URL(page.url()).hash.slice(1)).get('s'),String(seed));
  // Fourth audio field selects a register. Derive hands only from the
  // matching native audit, after matching every key and both endpoints.
  const equal=(a,b)=>a.length===b.length && a.every((v,j)=>Math.abs(v-b[j])<1e-7);
  assert.ok(equal(r.bass,ref.bass));
  for(const [i,c] of ref.contacts.entries())
    assert.ok(equal([c.m,c.on,c.off],r.bridge.notes[i].slice(0,3)),String(i));
  assert.equal(ref.contacts.filter(c=>c.hand==='R').length,r.bridge.plucks);
  const cut=r.bass[ref.count], rows=ref.contacts.filter(c=>c.on<cut);
  const counts=list=>({left:list.filter(c=>c.hand==='L').length,right:list.filter(c=>c.hand==='R').length});
  const opening={cut,...counts(rows),events:r.bass.slice(0,ref.count).map((t,i)=>{
    const slice=rows.filter(c=>t<=c.on && c.on<r.bass[i+1]);
    return {index:i,bass:ref.score[i][0],...counts(slice)};
  })};
  console.log(label,'bridge',request.config.florid,r.bridge.sha256,'L/R',opening.left,opening.right);
  await page.waitForFunction(t=>player.now>=t,{timeout:120000},cut);
  const strikes=await page.evaluate(()=>window.strikes);
  await page.click('#stop');
  const actual=r.notes.filter(n=>n[1]<cut);
  assert.equal(actual.length,rows.length);
  for(const [i,key] of actual.entries()) assert.ok(equal(key,strikes[i]),String(i));
  const voice=await render(page,actual,cut,label);
  assert.deepEqual(errors,[]);
  assert.deepEqual(blocked,[]);
  assert.equal(JSON.parse(await get('checkpoint.json')).session,info.session);
  const report={session:info.session,checkpoint:info.checkpoint,manifest,url,name,level,
    config:request.config,bridge:r.bridge,notes:r.notes,bass:r.bass,closed:r.closed,
    length:r.length,strikes,opening,voice,errors,blocked};
  await writeFile(resolve(out,label+'.json'),JSON.stringify(report,null,2)+'\n',fileOptions);
  console.log(resolve(out,label+'.wav'),voice.peak,voice.sha256);
}

console.log('Session',info.session,'output',out);
const browser=await pup.launch({headless:true,pipe:true,executablePath:process.env.CHROME_PATH||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--mute-audio','--disable-background-networking','--disable-extensions',
    '--proxy-server=http://127.0.0.1:1','--proxy-bypass-list=127.0.0.1',
    '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1']});
try {
  for(const [name,level,seed] of cases){
    const page=await browser.newPage();
    try {await observe(page,name,level,seed);}
    finally {await page.close();}
  }
} finally {await browser.close();}
