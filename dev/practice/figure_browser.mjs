// node dev/practice/figure_browser.mjs 8859   (or 8854, optional session prefix)
// node dev/practice/figure_browser.mjs 8854 26f33c979868 whole
// Observe the ordinary five-D Play request and verify each contact at the
// sampler. Keep distinct port folders. Never replace an existing take.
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
const port=Number(process.argv[2]);
assert.ok([8859,8854].includes(port));
const lab='http://127.0.0.1:'+port+'/labs/continuonet/';
const whole=process.argv[4]==='whole';
assert.ok(!process.argv[4] || whole);
const seed=71111, levels=whole?[.5]:[.5,1,.75,.25,0];
const fileOptions={flag:'wx'};
const sha=x=>createHash('sha256').update(x).digest('hex');
// Preserve the literal saved reduction independently of the changing catalog.
const original=new URLSearchParams({
  k:'Dm',m:'4/4',n:'1',s:String(seed),
  b:'D3*4 | '.repeat(5)+'C3*2 Bb2:5-6*2 | A2:#*2 B2:6*2 | C3*2 G2*1 A2:#*1 | '+
    'Bb2*4 | Bb2*2 A2:#*2 | G2*2 A2:4-#*2 | D3*4',
  i:'harpsichord',q:'58',g:'air',r:'italian'
});
assert.ok(original.get('b').startsWith('D3*4 | '.repeat(5)+'C3*2 '));
const get=async path=>{
  const response=await fetch(lab+path,{redirect:'error'});
  assert.ok(response.ok,path);
  return Buffer.from(await response.arrayBuffer());
};
const info=JSON.parse(await get('checkpoint.json'));
assert.ok(info.practice && /^[a-f0-9]{64}$/.test(info.session));
assert.equal(info.checkpoint,'4f134d4cd3f6c2ba8512222fc977adf8a3b8279a822d211ca3a5f7bea99529c2');
if(process.argv[3]) assert.ok(info.session.startsWith(process.argv[3]),info.session);
const out=resolve(local,'figure',String(port));
await mkdir(out,{recursive:true});
const manifest={};
for(const file of ['audio.js','instrument.json','worker.js','bridge.py','script.js'])
  manifest[file]=sha(await get(file));
const labelOf=level=>(whole?'whole-':'pedal-')+Math.round(100*level);
const opening=whole?JSON.parse(await readFile(resolve(out,'pedal-50.json'))):null;
if(whole) {
  assert.equal(opening.session,info.session);
  assert.equal(opening.voice.sha256,sha(await readFile(resolve(out,'pedal-50.wav'))));
}
function urlOf(level) {
  const params=new URLSearchParams(original);
  params.set('s',String(seed));
  params.set('t','micro');
  params.set('c','italian');
  if(level) params.set('e',String(level));
  else params.set('o','0');
  return lab+'?seed='+seed+'#'+params;
}
const seen=new Set(await readdir(out));
const todo=[];
for(const level of levels) {
  const id=labelOf(level);
  if(!seen.has(id+'.json') && !seen.has(id+'.wav')) {todo.push(level); continue;}
  const old=JSON.parse(await readFile(resolve(out,id+'.json')));
  assert.equal(old.session,info.session,'Refusing to overwrite prior session');
  assert.equal(old.url,urlOf(level));
  assert.equal(old.voice.sha256,sha(await readFile(resolve(out,id+'.wav'))));
  if(whole) assert.equal(old.bridge.sha256,opening.bridge.sha256);
}
if(!todo.length) {console.log('Verified all existing takes',out);process.exit(0);}

// Recreate only the verified strikes in the mounted harpsichord.
// Allow releases to ring into the stock room. Do not normalize or add fades.
async function render(page,notes,cut,label,control) {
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
  let difference;
  if(control) {
    // Compare the two opening renders on their shared time axis. Preserve
    // any extra duration in the WAV, and report each end time separately.
    const original=await readFile(resolve(local,'figure','8859',label+'.wav'));
    assert.equal(sha(original),control.voice.sha256);
    const bytes=Math.min(original.length,wav.length);
    let first=null,maxLsb=0,power=0;
    for(let i=44;i<bytes;i+=2) {
      const d=Math.abs(wav.readInt16LE(i)-original.readInt16LE(i));
      if(d>1) first??=Math.floor((i-44)/4)/sr;
      maxLsb=Math.max(maxLsb,d);
      power+=d*d;
    }
    difference={control:control.session,controlEnd:control.cut,controlContacts:control.notes.length,
      controlSHA256:control.voice.sha256,first,maxLsb,
      deltaRmsDb:power?10*Math.log10(power/((bytes-44)/2*32768**2)):null};
  }
  await writeFile(resolve(out,label+'.wav'),wav,fileOptions);
  return {peak,sha256:sha(wav),sr,seconds:audio.length/(sr*4),openingEnd:whole?opening.cut:cut,difference};
}

async function observe(page,level) {
  const label=labelOf(level),url=urlOf(level);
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
  const config=request.config;
  for(const [field,value] of Object.entries({instrument:'harpsichord',key:'Dm',meter:4,
      bpm:58,timing:'micro',school:'diruta',closing:'italian',style:'air',passes:1}))
    assert.equal(config[field],value,field);
  assert.ok(config.text.startsWith('D3*4 | '.repeat(5)+'C3*2 '));
  assert.ok(r.closed && r.bass.length>5 && r.bridge.sha256);
  if(whole) {
    assert.deepEqual(config,opening.config);
    assert.equal(r.bridge.sha256,opening.bridge.sha256);
    assert.deepEqual(r.bridge,opening.bridge);
    assert.deepEqual(r.notes.filter(n=>n[1]<opening.cut),opening.notes);
  }
  const cut=whole?r.length:r.bass[5];
  const notes=r.notes.filter(n=>n[1]<cut);
  if(whole) assert.equal(notes.length,r.bridge.notes.length);
  // Let the first live contacts through. Then advance only the lookahead
  // clock while keeping the original absolute AudioContext times intact.
  await page.waitForFunction(()=>player.now>=.1 && strikes.length>0,{timeout:15000});
  const {strikes,live}=await page.evaluate(cut=>{
    const live=window.strikes.length;
    Object.defineProperty(player,'now',{value:cut});
    player.tick();
    return {strikes:window.strikes.slice(0,reading.notes.filter(n=>n[1]<cut).length),live};
  },cut);
  assert.equal(strikes.length,notes.length);
  for(const [i,key] of notes.entries())
    assert.ok(key.every((v,k)=>Math.abs(v-strikes[i][k])<1e-7),String(i));
  await page.click('#stop');
  let index=0;
  const boundaries=whole?config.text.split('|').map(bar=>{
    const start=r.bass[index];
    index+=bar.trim().split(/\s+/).length;
    return start;
  }):r.bass.slice(0,5);
  if(whole) assert.equal(index,r.bass.length);
  const bars=boundaries.map((start,i)=>{
    const end=boundaries[i+1]??cut;
    return {start,end,contacts:notes.filter(n=>n[1]>=start && n[1]<end)};
  });
  assert.equal(bars.flatMap(b=>b.contacts).length,notes.length);
  let other;
  if(port===8854 && !whole) {
    other=JSON.parse(await readFile(resolve(local,'figure','8859',label+'.json')));
    assert.deepEqual(config,other.config);
    for(const file of ['audio.js','instrument.json']) assert.equal(manifest[file],other.manifest[file]);
    console.log('Shared schedule',label,other.bridge.sha256===r.bridge.sha256);
  }
  assert.deepEqual(errors,[]);
  assert.deepEqual(blocked,[]);
  assert.equal(JSON.parse(await get('checkpoint.json')).session,info.session);
  const voice=await render(page,notes,cut,label,other);
  if(other) console.log('First wet change',voice.difference.first,'RMS delta',voice.difference.deltaRmsDb);
  const report={session:info.session,checkpoint:info.checkpoint,manifest,port,url,level,config,
    bridge:r.bridge,notes,bass:whole?r.bass:r.bass.slice(0,6),cut,bars,strikes,live,advancedTransportClock:true,voice};
  await writeFile(resolve(out,label+'.json'),JSON.stringify(report,null,2)+'\n',fileOptions);
  console.log(resolve(out,label+'.wav'),r.bridge.sha256,notes.length,voice.peak);
}

console.log('Session',info.session,'output',out);
const browser=await pup.launch({headless:true,pipe:true,executablePath:process.env.CHROME_PATH||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--mute-audio','--disable-background-networking','--disable-extensions',
    '--proxy-server=http://127.0.0.1:1','--proxy-bypass-list=127.0.0.1',
    '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1']});
try {
  for(const level of todo) {
    const page=await browser.newPage();
    try {await observe(page,level);}
    finally {await page.close();}
  }
} finally {await browser.close();}
