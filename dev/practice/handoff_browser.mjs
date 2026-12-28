// node dev/practice/handoff_browser.mjs 8850
// node dev/practice/handoff_browser.mjs 8853 SESSION_PIN
// node dev/practice/handoff_browser.mjs 8855 SESSION_PIN
// 8855 compares to 8850 and verifies the seven previously captured 8853 readings.
// Append --index on the trial for offline verification and listening pairs.
// Capture each real Play request once. Verify every sample and render both
// the opening and full performance at original gain in the installed room.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {resolve} from 'node:path';
import {mkdir,readdir,readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';

const root=fileURLToPath(new URL('../../',import.meta.url));
const local=resolve(root,'local/instrument_practice');
const site=process.env.CONTINUONET_SITE || resolve(root,'../cbassuarez.github.io');
const pup=createRequire(resolve(site,'package.json'))('puppeteer-core');

const port=Number(process.argv[2]),trial=port!==8850;
assert.ok([8850,8853,8855].includes(port));
const lab='http://127.0.0.1:'+port+'/labs/continuonet/';
const controlPin='150e45ecdf36225d9208cbaa182357996ee73fa00e4584b53ec301c4553674ff';
const previousPin='a69eb74ee5e778baaf0a1fc5632b5c2aec4ec3f316ef71fc793b46a627f76ce2';
const pin=trial?process.argv[3]:controlPin;
assert.match(pin,/^[a-f0-9]{12,64}$/);
const folder=resolve(local,'handoff/listen'),out=resolve(folder,String(port));
const fileOptions={flag:'wx'};
const sha=x=>createHash('sha256').update(x).digest('hex');
const read=async path=>JSON.parse(await readFile(path,'utf8'));
const {parse,forPlayer}=await import(pathToFileURL(resolve(site,'public/labs/continuonet/music.js')));
const pedal={seed:71111,key:'Dm',bpm:58,closing:'italian',bass:50,
  text:'D3*4 | '.repeat(5)+'C3*2 Bb2:5-6*2 | A2:#*2 B2:6*2 | C3*2 G2*1 A2:#*1 | '+
    'Bb2*4 | Bb2*2 A2:#*2 | G2*2 A2:4-#*2 | D3*4'};
const bb={seed:73152,key:'Bb',bpm:63,closing:'key',bass:46,
  text:'Bb2*4 | '.repeat(5)+'F3:7*4 | Bb2*4'};
const cases=[.5,.25,.75,1,0].map(level=>({...pedal,level,label:'pedal-'+Math.round(level*100)}));
cases.splice(1,0,{...bb,level:1,label:'bb-100'},{...bb,level:.5,label:'bb-50'});

function urlOf({key,seed,text,bpm,closing,level}) {
  const params=new URLSearchParams({k:key,m:'4/4',n:1,s:seed,b:text,i:'harpsichord',q:bpm,
    g:'air',r:'italian',t:'micro',c:closing});
  if(level) params.set('e',level);
  else params.set('o','0');
  return lab+'?seed='+seed+'#'+params;
}
function expected({key,text,bpm,seed,closing,level}) {
  const played=forPlayer({key,meter:'4/4',passes:1,notes:parse(text,key),finish:false});
  assert.ok(!played.hands.length && !played.light.length && !played.silent.length && !played.finish);
  return {text:played.text,key,meter:4,passes:1,seed,tries:4,silent:[],instrument:'harpsichord',
    bpm,timing:'micro',closing,style:'air',school:'diruta',florid:level};
}
async function checkPrevious(label,r) {
  const old=await read(resolve(folder,'8853',label+'.json'));
  assert.equal(old.session,previousPin);
  assert.deepEqual(old.config,r.config);
  for(const k of ['sha256','seed','notes','length','bass'])
    assert.deepEqual(old.bridge[k],r.bridge[k],label+' '+k);
  assert.deepEqual(old.notes,r.notes);
  assert.deepEqual(old.recordings,r.recordings);
  assert.equal(old.strikes.length,r.strikes.length);
  for(const [i,n] of old.strikes.entries())
    assert.ok(n.every((v,j)=>Math.abs(v-r.strikes[i][j])<1e-7),label+' strike '+i);
  return {session:old.session,sha256:old.bridge.sha256,matchingContacts:old.strikes.length};
}
if(trial && process.argv[4]==='--index') {
  await summarize();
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
const seen=new Set(await readdir(out)),todo=[];
for(const item of cases) {
  const {label}=item;
  const files=[label+'.json',label+'.wav','whole-'+label+'.wav'];
  if(!files.some(file=>seen.has(file))) {todo.push(item);continue;}
  const old=await read(resolve(out,files[0]));
  assert.equal(old.session,info.session,'Refusing to overwrite a prior session');
  assert.equal(old.url,urlOf(item));
  assert.deepEqual(old.config,expected(item));
  assert.equal(old.voice.sha256,sha(await readFile(resolve(out,files[1]))));
  assert.equal(old.whole.sha256,sha(await readFile(resolve(out,files[2]))));
}
if(!todo.length) { console.log('Verified existing renders in',out);process.exit(0); }

// Recreate only the verified strikes in the mounted harpsichord.
// Allow releases to ring into the stock room. Do not normalize or add fades.
async function render(page,notes,cut,label,control) {
  const sr=44100;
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
  let difference;
  if(control) {
    // Compare the two opening renders on their shared time axis. Preserve
    // any extra duration in the WAV, and report each end time separately.
    const original=await readFile(resolve(folder,'8850',label+'.wav'));
    assert.equal(sha(original),control.sha256);
    const bytes=Math.min(original.length,wav.length);
    let first=null,maxLsb=0,power=0;
    for(let i=44;i<bytes;i+=2) {
      const d=Math.abs(wav.readInt16LE(i)-original.readInt16LE(i));
      if(d>1) first??=Math.floor((i-44)/4)/sr;
      maxLsb=Math.max(maxLsb,d);
      power+=d*d;
    }
    difference={control:controlPin,controlEnd:control.end,controlContacts:control.contacts,
      controlSHA256:control.sha256,first,maxLsb,
      deltaRmsDb:power?10*Math.log10(power/((bytes-44)/2*32768**2)):null};
  }
  await writeFile(resolve(out,label+'.wav'),wav,fileOptions);
  return {peak,rmsDb,sideDb,sha256:sha(wav),pcmSHA256:sha(audio),sr,seconds:audio.length/(sr*4),
    end:cut,contacts:notes.length,difference};
}


async function observe(page,item) {
  const {level,seed,label}=item,url=urlOf(item);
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

  const config=request.config;
  assert.deepEqual(config,expected(item));
  assert.ok(r.closed && r.bass.length>5 && r.bridge.sha256);
  assert.equal(r.bridge.seed,request.result.seed);
  const retry=r.bridge.seed!==seed;
  if(retry) console.warn(label,'seed retry',seed,'->',r.bridge.seed);
  assert.deepEqual(request.result.notes,r.bridge.notes);
  assert.deepEqual(r.bridge.notes.slice().sort((a,b)=>a[1]-b[1]),r.notes);
  assert.deepEqual(r.bridge.bass,r.bass);
  assert.equal(r.bridge.length,r.length);
  // The lookahead clock advances after the first live contacts. AudioContext
  // timestamps are unchanged, so the scheduler still issues the entire take.
  await page.waitForFunction(()=>player.now>=.1 && strikes.length>0,{timeout:15000});
  const {strikes,sources,live}=await page.evaluate(()=>{
    const live=window.strikes.length;
    Object.defineProperty(player,'now',{value:player.length});
    player.tick();
    return {strikes:window.strikes,sources:window.sources,live};
  });
  await page.click('#stop');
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
  let index=0;
  const boundaries=config.text.split('|').map(bar=>{
    const start=r.bass[index];
    index+=bar.trim().split(/\s+/).length;
    return start;
  });
  assert.equal(index,r.bass.length);
  const bars=boundaries.map((start,i)=>{
    const end=boundaries[i+1]??r.length;
    return {start,end,contacts:r.notes.filter(n=>n[1]>=start && n[1]<end),
      held:r.notes.filter(n=>n[1]<start && n[2]>start)};
  });
  assert.equal(bars.flatMap(b=>b.contacts).length,r.notes.length);
  for(let i=0;i<5;i++)
    assert.ok(bars[i].contacts.some(n=>n[0]===item.bass),'missing bass at bar '+(i+1));
  const cut=boundaries[5],notes=r.notes.filter(n=>n[1]<cut);
  let control;
  if(trial) {
    control=await read(resolve(folder,'8850',label+'.json'));
    assert.equal(control.session,controlPin);
    assert.deepEqual(control.config,config);
    assert.equal(control.checkpoint,info.checkpoint);
    for(const file of ['audio.js','strings.js','instrument.json','samples/room.flac'])
      assert.equal(manifest[file],control.manifest[file],file);
    for(const [sample,hash] of Object.entries(control.recordings))
      if(sample in recordings) assert.equal(recordings[sample],hash);
    if(level===0) assert.deepEqual(r.notes,control.bridge.notes.slice().sort((a,b)=>a[1]-b[1]));
  }
  assert.deepEqual(errors,[]);
  assert.deepEqual(blocked,[]);
  const voice=await render(page,notes,cut,label,control?.voice);
  const whole=await render(page,r.notes,r.length,'whole-'+label,control?.whole);
  assert.equal(JSON.parse(await get('checkpoint.json')).session,info.session);
  const report={session:info.session,checkpoint:info.checkpoint,manifest,port,url,level,config,retry,
    bridge:r.bridge,notes,bass:r.bass,cut,bars,strikes,sources,recordings,live,advancedTransportClock:true,
    voice,whole};
  if(port===8855) report.previous=await checkPrevious(label,report);
  await writeFile(resolve(out,label+'.json'),JSON.stringify(report,null,2)+'\n',fileOptions);
  console.log(label,r.bridge.sha256,notes.length,'opening',r.notes.length,'total',voice.difference??'');
}

console.log('Session',info.session,'output',out);
const browser=await pup.launch({headless:true,pipe:true,executablePath:process.env.CHROME_PATH||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--mute-audio','--disable-background-networking','--disable-extensions',
    '--proxy-server=http://127.0.0.1:1','--proxy-bypass-list=127.0.0.1',
    '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1']});
try {
  for(const item of todo) {
    const page=await browser.newPage();
    try {await observe(page,item);}
    finally {await page.close();}
  }
} finally {await browser.close();}

// Compare only files obtained from the two audited Play requests. The
// short pair is a convenience copy at the same gain, before then after.
async function summarize() {
  async function store(name,data) {
    const file=resolve(folder,name);
    try {await writeFile(file,data,fileOptions);}
    catch(error) {
      if(error.code!=='EEXIST') throw error;
      assert.equal(sha(await readFile(file)),sha(data),'different existing '+name);
    }
  }
  async function raw(r,label,whole=false) {
    const voice=whole?r.whole:r.voice;
    const wav=await readFile(resolve(folder,String(r.port),(whole?'whole-':'')+label+'.wav'));
    assert.equal(sha(wav),voice.sha256);
    assert.equal(sha(wav.subarray(44)),voice.pcmSHA256);
    assert.equal(wav.readUInt32LE(24),44100);
    assert.equal(wav.readUInt16LE(22),2);
    assert.equal(wav.length,44+4*Math.round(44100*voice.seconds));
    return wav;
  }
  const rows=[],md=['# Harpsichord listening checks','',
    'The first recording in each short pair is the control. The trial enters at 5.6 seconds.',
    'Each clip uses the original gain with a short fade at each edge.','',
    '| Request | Control | Trial | Opening RMS difference | Short pair |',
    '| --- | --- | --- | --- | --- |'];
  for(const item of cases) {
    const {label}=item;
    const a=await read(resolve(folder,'8850',label+'.json'));
    const b=await read(resolve(out,label+'.json'));
    assert.equal(a.session,controlPin);
    assert.ok(b.session.startsWith(pin));
    assert.equal(a.url,b.url.replace(':'+port+'/',':8850/'));
    assert.equal(b.url,urlOf(item));
    assert.deepEqual(a.config,b.config);
    assert.deepEqual(a.bass,b.bass);
    assert.equal(a.bridge.length,b.bridge.length);
    const files=[];
    for(const r of [a,b]) {
      files.push(await raw(r,label));
      await raw(r,label,true);
    }
    const key=r=>({url:r.url,session:r.session,requested:r.config.seed,played:r.bridge.seed,
      sha256:r.bridge.sha256,opening:r.voice.sha256,whole:r.whole.sha256,
      openingContacts:r.notes.length,allContacts:r.strikes.length});
    const diff=(x,y)=>x.bridge.notes.filter(n=>!y.bridge.notes.some(v=>v.every((p,i)=>p===n[i])));
    const row={label,control:key(a),trial:key(b),removed:diff(a,b),added:diff(b,a),
      opening:b.voice.difference,full:b.whole.difference};
    if(port===8855) {
      row.previous=await checkPrevious(label,b);
      assert.deepEqual(row.previous,b.previous);
    }
    if(row.opening.first!==null) {
      const sr=44100,first=Math.floor(row.opening.first*10)/10-2;
      const offset=44+4*Math.round(sr*first);
      const clips=files.map(wav=>{
        const cut=Buffer.from(wav.subarray(offset,offset+4*sr*5));
        assert.equal(cut.length,4*sr*5);
        for(const edge of [0,1]) {
          const n=Math.round(sr*(edge ? .10 : .025));
          for(let t=0;t<n;t++) for(const ch of [0,2]) {
            const i=(edge?cut.length-(t+1)*4:t*4)+ch;
            cut.writeInt16LE(Math.round(cut.readInt16LE(i)*t/(n-1)),i);
          }
        }
        return cut;
      });
      const bytes=Buffer.concat([files[0].subarray(0,44),clips[0],Buffer.alloc(4*sr*.6),clips[1]]);
      bytes.writeUInt32LE(bytes.length-8,4);
      bytes.writeUInt32LE(bytes.length-44,40);
      const name=port+'/'+label+'-pair.wav';
      await store(name,bytes);
      row.pair={name,sha256:sha(bytes),start:first,duration:5,trialStart:5.6,
        fadeIn:.025,fadeOut:.1,silence:.6};
    } else {
      assert.deepEqual(a.bridge.notes,b.bridge.notes);
      for(const w of [row.opening,row.full])
        assert.ok(w.maxLsb<=1 && (w.deltaRmsDb===null || w.deltaRmsDb< -115));
    }
    rows.push(row);
    md.push('| '+label+' | [Play](<'+a.url+'>) | [Play](<'+b.url+'>) | '+
      (row.opening.first===null?'Within one PCM step':row.opening.deltaRmsDb.toFixed(2)+' dBFS')+
      ' | '+(row.pair?'[WAV]('+row.pair.name+')':'Same contacts')+' |');
  }
  const suffix=port===8855?'-8855':'';
  await store('manifest'+suffix+'.json',JSON.stringify(rows,null,2)+'\n');
  await store('urls'+suffix+'.md',md.join('\n')+'\n');
  console.log('Verified',rows.length,'sets in',folder);
}
