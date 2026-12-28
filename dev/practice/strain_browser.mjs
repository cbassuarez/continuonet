// node dev/practice/strain_browser.mjs 61483
// node dev/practice/strain_browser.mjs TRIAL_PORT SESSION_SHA
// Append --compare to the trial command after capturing both mounts.
// Compare the three binary Loure schedules against real Play. Reopen
// each saved take through the player. Render the whole schedule before cuts.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {resolve} from 'node:path';
import {mkdir,readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';

const root=fileURLToPath(new URL('../../',import.meta.url));
const local=resolve(root,'local/instrument_practice');
const site=process.env.CONTINUONET_SITE || resolve(root,'../cbassuarez.github.io');
const pup=createRequire(resolve(site,'package.json'))('puppeteer-core');


const port=Number(process.argv[2]),trial=port!==61483;
assert.ok(Number.isInteger(port) && port>8859 && port<65536);
const lab='http://127.0.0.1:'+port+'/labs/continuonet/';
const controlPin='e9af31f26f64bf97eaf7e4e8ac92e38037dacef15f3907fba872faaf4ddc684d';
const pin=trial?process.argv[3]:controlPin;
assert.match(pin,/^[a-f0-9]{12,64}$/);
const folder=resolve(local,'middle/strains/listen'),out=resolve(folder,String(port));
const fileOptions={flag:'wx'};
const sha=x=>createHash('sha256').update(x).digest('hex');
const read=async path=>JSON.parse(await readFile(path,'utf8'));
const {parse,forPlayer}=await import(pathToFileURL(resolve(site,'public/labs/continuonet/music.js')));


const {PRESETS}=await import('./presets.js');
const p=Object.values(PRESETS).flat().find(p=>p.name==='Loure');
assert.equal(p.form.order.join(''),'AABB');
const form={kind:'binary',order:p.form.order,counts:p.form.order.map(k=>
  p.form.sections[k].replaceAll('|',' ').trim().split(/\s+/).length)};
const written=forPlayer({meter:p.m,key:p.k,passes:1,notes:parse(p.b,p.k)});
assert.ok(!written.finish&&!written.light.length&&!written.hands.length&&!written.silent.length);
const panel=trial?await read(resolve(folder,'../trial.json')):null;
const cases=[];
for(const seed of [73581,73583,73580]) {
  const label='Loure-'+seed;
  const old=await read(resolve(folder,'../'+label+'.json'));
  assert.equal(old.session,controlPin);
  const change=trial?panel.results.find(row=>row.name===p.name&&row.seed===seed):null;
  if(trial) assert.equal(change.old,old.wireSHA256);
  const native=trial?change.reading:old;
  const cfg={text:written.text,key:p.k,meter:p.m,passes:1,seed,tries:4,silent:[],
    instrument:'harpsichord',bpm:old.bpm,timing:'auto',closing:'key',style:p.g,
    school:'couperin',florid:old.amount,form};
  const params=new URLSearchParams({k:p.k,m:p.m,n:p.n,s:seed,b:p.b,g:p.g,i:cfg.instrument});
  for(const k of ['r','f','q']) if(p[k]) params.set(k,p[k]);
  cases.push({label,cfg,seed,native,url:lab+'?seed='+seed+'#'+params,
    old:old.wireSHA256,delta:change?.delta??[],reports:change?.reports??[]});
}
const sr=44100;
if(process.argv[4]==='--compare') {
  assert.ok(trial);
  await compare();
  process.exit(0);
}
const get=async path=>{
  const response=await fetch(lab+path,{redirect:'error'});
  assert.ok(response.ok,path);
  return Buffer.from(await response.arrayBuffer());
};
const info=JSON.parse(await get('checkpoint.json'));
assert.ok(info.practice && /^[a-f0-9]{64}$/.test(info.session));
assert.equal(info.checkpoint,'4f134d4cd3f6c2ba8512222fc977adf8a3b8279a822d211ca3a5f7bea99529c2');
assert.ok(info.session.startsWith(pin),info.session);
await mkdir(out,{recursive:true});
const manifest={},samples=new Map();
for(const file of ['audio.js','strings.js','instrument.json','samples/room.flac','worker.js','bridge.py','script.js'])
  manifest[file]=sha(await get(file));
const map=JSON.parse(await get('instrument.json')).keys;

assert.equal(info.checkpoint,cases[0].native.checkpoint);
assert.ok((await get('script.js')).includes("return location.href.split('#')[0] + '#' + query;"));
const near=(a,b)=>Math.abs(a-b)<1e-7;
const tick=t=>Math.round(t*200)/200;
const save=(name,data)=>writeFile(resolve(out,name+'.json'),JSON.stringify(data,null,2)+'\n',fileOptions);

// Recreate only the verified strikes in the mounted harpsichord.
// Allow releases to ring into the stock room. Do not normalize or add fades.
async function render(page,notes,cut,label) {
  const length=Math.max(cut,...notes.map(n=>n[2]))+1.6;
  const {data,peak,rmsDb,sideDb}=await page.evaluate(async({notes,length,sr})=>{
    const {Keyboard}=await import('./audio.js');
    const context=new OfflineAudioContext(2,Math.ceil(length*sr),sr);
    const board=new Keyboard(context,'harpsichord');
    await board.load(new Set(notes.map(n=>n[0])),notes.some(n=>n[3]));
    const bus=context.createGain();
    bus.connect(board.input);
    for(const n of notes) board.note(...n,bus);
    const audio=await context.startRendering();
    const pcm=new Int16Array(2*audio.length);
    let peak=0,power=0,side=0;
    for(let channel=0;channel<2;channel++){
      const samples=audio.getChannelData(channel);
      for(let i=0;i<audio.length;i++){
        peak=Math.max(peak,Math.abs(samples[i]));
        power+=samples[i]*samples[i];
        pcm[2*i+channel]=Math.round(samples[i]*32767);
      }
    }
    const left=audio.getChannelData(0),right=audio.getChannelData(1);
    for(let i=0;i<audio.length;i++) side+=(left[i]-right[i])**2;
    const bytes=new Uint8Array(pcm.buffer);
    let binary='';
    for(let i=0;i<bytes.length;i+=16384)
      binary+=String.fromCharCode(...bytes.subarray(i,i+16384));
    return {data:btoa(binary),peak,rmsDb:10*Math.log10(power/pcm.length),sideDb:10*Math.log10(side/power)};
  },{notes,length,sr});
  assert.ok(peak>.001 && peak<1 && Number.isFinite(rmsDb) && Number.isFinite(sideDb),peak);
  const audio=Buffer.from(data,'base64'), header=Buffer.alloc(44);
  header.write('RIFF');header.writeUInt32LE(audio.length+36,4);header.write('WAVEfmt ',8);
  header.writeUInt32LE(16,16);header.writeUInt16LE(1,20);header.writeUInt16LE(2,22);
  header.writeUInt32LE(sr,24);header.writeUInt32LE(sr*4,28);header.writeUInt16LE(4,32);
  header.writeUInt16LE(16,34);header.write('data',36);header.writeUInt32LE(audio.length,40);
  const wav=Buffer.concat([header,audio]);

  await writeFile(resolve(out,label+'.wav'),wav,fileOptions);
  return {peak,rmsDb,sideDb,sha256:sha(wav),pcmSHA256:sha(audio),sr,seconds:audio.length/(sr*4),
    end:cut,contacts:notes.length};
}
async function observe(page,item,saved) {
  const {label,native,cfg}=item,url=saved||item.url;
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
  await page.goto(url,{timeout:180000});
  console.log(label,'opened',await page.title());
  try {
    await page.waitForSelector('html:not(.loading) #preset',{timeout:45000});
  } catch(error) {
    console.log(await page.evaluate(()=>({classes:document.documentElement.className,
      text:document.body.innerText.slice(-350),last:performance.getEntriesByType('resource').slice(-10).map(r=>r.name)})));
    throw error;
  }
  assert.equal(await page.$eval('#instrument',el=>el.value),'harpsichord');

  assert.equal(await page.$eval('#take',el=>el.dataset.state==='sent'),Boolean(saved));
  await page.evaluate(async()=>{
    const {Performance,Keyboard}=await import('./audio.js');
    const add=Performance.prototype.add,note=Keyboard.prototype.note;
    window.strikes=[];
    window.sources=[];
    const source=Keyboard.prototype.source;
    Keyboard.prototype.source=function(sample,rate,gain,at,until,tau,...args){
      if(window.player && this===player.instrument)
        sources.push({sample,rate,gain,on:at-player.start,off:until?until-player.start:0,tau});
      return source.call(this,sample,rate,gain,at,until,tau,...args);
    };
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
    await page.waitForFunction(()=>window.reading || requests.some(r=>r.result?.error),{timeout:180000});
  } catch(error) {
    console.log(await page.evaluate(()=>({requests:requests.map(r=>[r.id,r.config.florid,r.result?.sha256,r.result?.error]),
      footer:document.querySelector('#local-error')?.textContent,text:document.body.innerText.slice(-400)})));
    throw error;
  }
  const r=await page.evaluate(()=>({...window.reading,requests:window.requests}));
  assert.ok(r.bridge,JSON.stringify(r.requests.map(x=>x.result?.error)));

  assert.ok(r.closed && r.notes.length===native.contacts,JSON.stringify([r.notes.length,native.contacts,r.bridge.sha256,native.wireSHA256]));
  if(!saved) {
    const request=r.requests.find(x=>x.result?.sha256===r.bridge.sha256);
    assert.ok(request);
    assert.deepEqual(request.config,cfg);
    assert.equal(r.bridge.seed,native.seed);
    assert.equal(r.bridge.sha256,native.wireSHA256);
    assert.deepEqual(request.result.notes,r.bridge.notes);
    assert.deepEqual(r.bridge.notes.slice().sort((a,b)=>a[1]-b[1]),r.notes);
    assert.deepEqual(r.bass,r.bridge.bass);
    assert.equal(r.length,r.bridge.length);
    assert.equal(r.bass.length,form.counts.reduce((a,b)=>a+b,0));
    assert.equal(r.bridge.trace.kind,'binary');
    assert.deepEqual(r.bridge.trace.sections,native.sections.map(({lines,preview,cut,...rest})=>rest));
    for(const section of native.sections) for(const line of section.lines) {
      for(const [k,{on,off}] of line.contacts.entries())
        assert.ok(r.notes.some(([m,a,b])=>m===line.keys[k] && near(a,on) && near(b,off)),label+' missed line');
    }
  } else {
    assert.equal(r.bridge.sha256,undefined);
    assert.equal(r.bridge.rounds,1);
  }
  // The lookahead clock advances after the first live contacts. AudioContext
  // timestamps are unchanged, so the scheduler still issues the entire take.
  await page.waitForFunction(()=>player.now>=.1 && strikes.length>0,{timeout:15000});
  const {strikes,sources,live}=await page.evaluate(()=>{
    const live=window.strikes.length;
    Object.defineProperty(player,'now',{value:player.length+2});
    player.tick();
    return {strikes:window.strikes,sources:window.sources,live};
  });

  assert.equal(strikes.length,r.notes.length);
  let sourceIndex=0;
  const recordings={};
  for(const [i,n] of r.notes.entries()) {
    const [m,on,off,octave]=n;
    assert.ok(n.every((v,k)=>Math.abs(v-strikes[i][k])<1e-7),String(i));
    const key=map[m], [name,rate,gain]=key.harpsichord;
    const db=value=>10**(value/20);
    const expectedSources=[[name,rate,db(gain),on,off]];
    if(octave) expectedSources.push([name,rate*key.octave,.38*db(gain),on+.0017,off]);
    expectedSources.push([key.release[0],key.release[1],.36*db(key.release[2]),off,0]);
    for(const [sample,rate,gain,a,b] of expectedSources) {
      const s=sources[sourceIndex++];
      assert.equal(s.sample,sample);
      assert.ok(Math.abs(s.rate-rate)<1e-7 && Math.abs(s.gain-gain)<1e-7);
      assert.ok(Math.abs(s.on-a)<1e-7 && Math.abs(s.off-b)<1e-7);
      if(!samples.has(sample)) samples.set(sample,sha(await get('samples/'+sample+'.mp3')));
      recordings[sample]=samples.get(sample);
    }
  }
  assert.equal(sources.length,sourceIndex);

  let link;
  if(!saved) {
    await page.waitForSelector('#take[data-state="made"] #share',{visible:true,timeout:30000+r.length*1000});
    await page.click('#share');
    await page.waitForFunction(()=>document.querySelector('#link').value.includes('&p='));
    link=await page.$eval('#link',el=>el.value);
    assert.ok(link.startsWith(lab));
  }
  assert.deepEqual(errors,[]);
  assert.deepEqual(blocked,[]);
  return {url,link,bridge:r.bridge,notes:r.notes,length:r.length,bass:r.bass,
    strikes,sources,recordings,live,advancedTransportClock:true};
}
async function perform(browser,item) {
  const page=await browser.newPage();
  let fresh;
  try {fresh=await observe(page,item);} finally {await page.close();}
  const saved=await browser.newPage();
  try {
    const replay=await observe(saved,item,fresh.link);
    const sorted=fresh.notes.slice().sort((a,b)=>a[1]-b[1]||a[0]-b[0]);
    assert.deepEqual(replay.notes,sorted.map(([m,a,b,k])=>[m,tick(a),tick(b),k]));
    assert.deepEqual(replay.bass,fresh.bass.map(tick));
    assert.equal(replay.length,tick(fresh.length));
    assert.deepEqual(replay.recordings,fresh.recordings);
    const voice=await render(saved,fresh.notes,fresh.length,item.label);
    assert.equal(JSON.parse(await get('checkpoint.json')).session,info.session);
    const run={session:info.session,checkpoint:info.checkpoint,
      policy:panel?.policy,manifest,
      item,port,fresh,replay,voice};
    await save(item.label,run);
    return run;
  } finally {await saved.close();}
}
const browser=await pup.launch({headless:true,pipe:true,executablePath:process.env.CHROME_PATH||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--mute-audio','--disable-background-networking','--disable-extensions',
    '--proxy-server=http://127.0.0.1:1','--proxy-bypass-list=127.0.0.1',
    '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1']});
try {
  for(const item of cases) {
    const previous=await read(resolve(out,item.label+'.json')).catch(e=>{if(e.code!=='ENOENT') throw e;});
    if(previous) {
      assert.equal(previous.session,info.session);
      assert.deepEqual(previous.item,item);
      assert.equal(sha(await readFile(resolve(out,item.label+'.wav'))),previous.voice.sha256);
    }
    const run=previous||await perform(browser,item);
    console.log(item.label,run.fresh.bridge.sha256,run.voice);
  }
} finally {await browser.close();}

// Offline only. Ignore a one-step difference caused by rounding the reverb
// to PCM16 when identifying the first changed sample. Keep all differences
// in the residual power calculation.
function difference(a,b) {
  assert.equal(a.length,b.length);
  let first=null,last=null,power=0,maxLsb=0,changed=0;
  for(let k=0;k<a.length;k+=2) {
    const d=Math.abs(a.readInt16LE(k)-b.readInt16LE(k));
    if(d>1) {
      last=Math.floor(k/4)/sr;
      first??=last;
    }
    if(d) changed++;
    maxLsb=Math.max(d,maxLsb);
    power+=d*d;
  }
  return {first,last,changed,maxLsb,rmsDb:power?10*Math.log10(power/(a.length/2*32768**2)):null};
}
async function emit(name,data) {
  const p=resolve(out,name);
  try {await writeFile(p,data,fileOptions);}
  catch(e) {
    if(e.code!=='EEXIST') throw e;
    assert.equal(sha(data),sha(await readFile(p)),name+' already contains different results');
  }
}
async function capture(item,id) {
  const dir=resolve(folder,String(id)),run=await read(resolve(dir,item.label+'.json'));
  const wav=await readFile(resolve(dir,item.label+'.wav'));
  assert.ok(run.session.startsWith(id===61483?controlPin:pin));
  assert.equal(run.port,id);
  assert.deepEqual(run.item.cfg,item.cfg);
  assert.equal(run.fresh.bridge.sha256,id===61483?item.old:item.native.wireSHA256);
  if(id!==61483) {
    assert.equal(run.policy,panel.policy);
    assert.deepEqual(run.item,item);
  }
  assert.equal(sha(wav),run.voice.sha256);
  assert.equal(wav.readUInt32LE(24),sr);
  assert.equal(sha(wav.subarray(44)),run.voice.pcmSHA256);
  return {run,wav};
}
async function compare() {
  const results=[],duration=6,pause=.6;
  const links=['# Loure in 6/4, both strains repeated','',
    'Control first. The trial starts at 6.6 s after a 600 ms pause. The room renders are at the original gain with short fades at the excerpt edges.',''];
  for(const item of cases) {
    const {label,seed,cfg}=item,meter=cfg.meter;
    const [a,b]=await Promise.all([capture(item,61483),capture(item,port)]);
    const x=a.run.fresh,y=b.run.fresh;
    for(const file of ['audio.js','strings.js','script.js','instrument.json','samples/room.flac'])
      assert.equal(a.run.manifest[file],b.run.manifest[file]);
    assert.deepEqual(x.recordings,y.recordings);
    assert.deepEqual(x.bass,y.bass);
    assert.equal(x.length,y.length);
    assert.equal(x.notes.length,y.notes.length);
    const delta=x.notes.flatMap((v,i)=>v.every((n,j)=>n===y.notes[i][j])?[]:[{i,before:v,after:y.notes[i]}]);
    const selected=item.reports.filter(r=>r.selected), move=selected[0], change=item.delta[0];
    const changed=seed!==73580;
    const full=difference(a.wav.subarray(44),b.wav.subarray(44));
    const replayDelta=a.run.replay.notes.flatMap((v,i)=>v.every((n,j)=>n===b.run.replay.notes[i][j])?
      []:[{i,before:v,after:b.run.replay.notes[i]}]);
    assert.equal(selected.length,changed?1:0);
    assert.equal(item.delta.length,selected.length);
    assert.equal(delta.length,changed?2:0);
    assert.equal(replayDelta.length,delta.length);
    for(const [k,section] of x.bridge.trace.sections.entries()) {
      const after=y.bridge.trace.sections[k];
      assert.equal(section.label,after.label);
      assert.equal(section.seed,after.seed);
      assert.equal(section.midiSHA256!==after.midiSHA256,changed && k===move.strain);
    }
    let preChange,firstFromRelease;
    if(changed) {
      assert.deepEqual(delta.map(d=>d.i),move.wire);
      for(const [i,d] of delta.entries()) for(const arm of ['before','after']) {
        const [m,on,off,oct]=d[arm], c=change[arm][i];
        assert.equal(m,move.pair[i]);
        assert.ok(Math.abs(c.on-on)<1e-7 && Math.abs(c.off-off)<1e-7);
        assert.equal(oct,d.before[3]);
        assert.deepEqual(replayDelta[i][arm],[m,Math.round(on*200)/200,Math.round(off*200)/200,oct]);
      }
      const [earlier,later]=delta;
      assert.equal(earlier.before[1],earlier.after[1]);
      assert.equal(later.before[2],later.after[2]);
      assert.ok(Math.abs(later.after[1]-later.before[1]-change.seconds)<1e-7);
      // Keep the raw residual, including small room differences before
      // the affected release. Separately locate the change at that lift.
      const boundary=Math.floor(sr*Math.min(earlier.before[2],earlier.after[2]));
      const cut=44+4*boundary;
      preChange=difference(a.wav.subarray(44,cut),b.wav.subarray(44,cut));
      assert.ok(preChange.maxLsb<=4 && (preChange.rmsDb??-Infinity)<-115);
      const offset=difference(a.wav.subarray(cut),b.wav.subarray(cut)).first;
      assert.ok(offset!==null && offset<.02);
      firstFromRelease=boundary/sr+offset;
      assert.ok(firstFromRelease<Math.min(later.before[1],later.after[1])+.02);
    } else {
      assert.ok(full.maxLsb<=1 && (full.rmsDb??-Infinity)<-115);
      assert.deepEqual(a.run.replay.notes,b.run.replay.notes);
    }
    const start=seed===73583?45.5:23.5;
    const first=Math.round(sr*start),n=Math.round(sr*duration);
    const crop=wav=>wav.subarray(44+4*first,44+4*(first+n));
    const edge=wav=>{
      const v=Buffer.from(crop(wav));
      assert.equal(v.length,4*n);
      for(let i=0;i<n;i++) {
        const f=Math.min(1,start?i/(sr*.025):1,(n-1-i)/(sr*.12));
        if(f<1) for(const k of [4*i,4*i+2]) v.writeInt16LE(Math.round(f*v.readInt16LE(k)),k);
      }
      return v;
    };
    const pair=Buffer.concat([a.wav.subarray(0,44),edge(a.wav),Buffer.alloc(Math.round(sr*pause)*4),edge(b.wav)]);
    pair.writeUInt32LE(pair.length-8,4);
    pair.writeUInt32LE(pair.length-44,40);
    const file=label+'-61483-then-'+port+'.wav';
    await emit(file,pair);
    const clip=difference(crop(a.wav),crop(b.wav));
    const excerpt={start,duration,pause,trialAt:duration+pause,file,sha256:sha(pair),clip};
    const receipts=[a.run,b.run].map(r=>({session:r.session,hash:r.fresh.bridge.sha256,voice:r.voice,
      play:r.fresh.url,saved:r.fresh.link,contacts:r.fresh.notes.length,restored:r.replay.notes.length}));
    results.push({label,seed,meter,cfg,move,change,delta,replayDelta,full,preChange,firstFromRelease,excerpt,receipts});
    links.push('## '+meter+' at '+cfg.bpm+' BPM, seed '+seed,'',
      '[Listen to both]('+file+') · Full reading '+start.toFixed(1)+'–'+(start+duration).toFixed(1)+' s','');
    if(changed) {
      const m=move.pair[1],note=['C','C♯','D','D♯','E','F','F♯','G','G♯','A','A♯','B'][m%12]+(Math.floor(m/12)-1);
      const seconds=[delta[1].before[1],delta[1].after[1]];
      links.push('Listen for '+note+' at '+(seconds[0]-start).toFixed(3)+' s, then at '+
        (duration+pause+seconds[1]-start).toFixed(3)+' s in the pair.','');
    } else links.push('Both readings retain the same notes and timing.','');
    for(const [i,r] of receipts.entries()) links.push('- '+(i?'Trial':'Control')+
      ' [Play](<'+r.play+'>) · [Saved](<'+r.saved+'>)');
    links.push('');
    console.log(label,full,clip);
  }
  await emit('comparison.json',JSON.stringify({sr,policy:panel.policy,results},null,2)+'\n');
  await emit('urls.md',links.join('\n'));
}
