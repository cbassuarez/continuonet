// Run after viol_transition_excerpt.py --prepare on the pinned pair. Serial muted localhost Play,
// packed replay and full stereo room render. Reuses sustain_browser's source probe.

import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile,writeFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';

const root=fileURLToPath(new URL('../../',import.meta.url));
const site=process.env.CONTINUONET_SITE||resolve(root,'../cbassuarez.github.io');
const pup=createRequire(resolve(site,'package.json'))('puppeteer-core');

const mounts=[
  [65445,'cb08837e124bfde714e2703d7422f4b8a7ac2d70b97af2791d88fa4a52b68624'],
  [56084,'4b0a54f1f7bedcd14809a24b5ceb5ff83f651a48ad56117c8369273c1068aa88']
];
const out=resolve(root,'local/instrument_practice/viol_transitions/listen');
const cases=JSON.parse(await readFile(resolve(out,'native.json'),'utf8'));
const emit=(path,data)=>writeFile(path,data,{flag:'wx'});
const sha=x=>createHash('sha256').update(x).digest('hex');
const sr=44100,fade=.12,silence=.6;
// Gavotta is a pickup in the mounted R120 catalog. Use that version.
const files=await Promise.all(['presets.js','pickup_dances.js'].map(f=>readFile(new URL(f,import.meta.url),'utf8')));
const {PRESETS}=await import('data:text/javascript;base64,'+Buffer.from(files.join('\n')).toString('base64'));
function playUrl({name,seed,spec},base) {
  const p=Object.values(PRESETS).flat().find(p=>p.name===name);
  const params=new URLSearchParams({k:p.k,m:p.m,n:p.n,s:seed,b:p.b,g:p.g,i:'viol',r:p.r,
    q:spec.bpm,e:spec.florid,t:spec.timing,c:spec.closing});
  return base+'?seed='+seed+'#'+params;
}
async function get(base,name) {
  const response=await fetch(base+name,{redirect:'error'});
  assert.equal(response.status,200,name);
  return Buffer.from(await response.arrayBuffer());
}

async function mount(port) {
  const base='http://127.0.0.1:'+port+'/labs/continuonet/';
  const info=JSON.parse(await get(base,'checkpoint.json'));
  assert.ok(info.practice && info.session);
  assert.equal(info.checkpoint,'4f134d4cd3f6c2ba8512222fc977adf8a3b8279a822d211ca3a5f7bea99529c2');
  const bank=await get(base,'recorded/viol/manifest.json');
  assert.equal(info.recordings.viol,sha(bank));
  const rows=JSON.parse(bank).notes;
  const samples=new Map(Object.values(rows).flat().map(r=>[r.file,r.sha256]));
  const modules={bank:sha(bank)};
  for(const name of ['strings.js','audio.js','take.js','script.js']) {
    const body=await get(base,name);
    if(name==='script.js') {
      // Only the local build has a long-link dialog without a shortener service.
      assert.ok(body.includes("return location.href.split('#')[0] + '#' + query;"));
      assert.ok(!body.includes('workers.dev'));
    }
    modules[name]=sha(body);
  }
  const data=await get(base,'recorded/viol/sustain.json');
  assert.equal(sha(data),info.sustain);
  const sustain=JSON.parse(data);
  assert.equal(sha(await get(base,'recorded/viol/sustain.wav')),sustain.audio);
  for(const [file,digest] of samples) assert.equal(sustain.files[file].sample,digest);
  return {base,session:info.session,checkpoint:info.checkpoint,modules,samples,rows,sustain,index:info.sustain};
}

// .loop, .loopStart and .loopEnd are written after .start(). Inspect the
// actual nodes after note() returns. Keep the precise offset passed to start.
async function hook() {
  const {Performance,Keyboard}=await import('./audio.js');
  const {sustainInfo}=await import('./strings.js');
  const add=Performance.prototype.add,note=Keyboard.prototype.note;
  const start=AudioBufferSourceNode.prototype.start;
  window.calls=[];
  let active;
  AudioBufferSourceNode.prototype.start=function(at,offset,...args) {
    if(active) active.push({node:this,at,offset:offset??0});
    return start.call(this,at,offset,...args);
  };
  const hashes=new Map();
  window.finishHashes=async()=>{
    const result=[];
    for(const buffer of hashes.keys()) {
      const channels=[];
      for(let i=0;i<buffer.numberOfChannels;i++) {
        const digest=await crypto.subtle.digest('SHA-256',buffer.getChannelData(i));
        channels.push(Array.from(new Uint8Array(digest),x=>x.toString(16).padStart(2,'0')).join(''));
      }
      result.push(channels);
    }
    return result;
  };
  Keyboard.prototype.note=function(m,on,off,tag,...args) {
    if(this!==(window.player?.instrument??window.board)) return note.call(this,m,on,off,tag,...args);
    const zero=window.player?.start??0;
    active=[];
    try {
      const file=note.call(this,m,on,off,tag,...args);
      const starts=active.map(({node,at,offset})=>{
        const buffer=node.buffer;
        if(!hashes.has(buffer)) hashes.set(buffer,hashes.size);
        const original=[...this.strings.ready].find(([,b])=>b===buffer)?.[0]??null;
        const restored=sustainInfo?.(buffer)??null;
        return {at:at-zero,offset,rate:node.playbackRate.value,loop:node.loop,
          loopStart:node.loopStart,loopEnd:node.loopEnd,original,restored,
          frames:buffer.length,sampleRate:buffer.sampleRate,bufferID:hashes.get(buffer)};
      });
      calls.push({note:[m,on-zero,off-zero,tag],file,starts});
      return file;
    } finally {active=null;}
  };
  Performance.prototype.add=function(r,...args) {
    window.player=this;
    const ret=add.call(this,r,...args);
    window.reading={sha:r.sha256,seed:r.seed,proposal:r.trace?.proposalSHA256,grips:r.trace?.grips,
      rounds:r.rounds,notes:structuredClone(this.notes),bass:this.bass.map(b=>b[0]),
      length:this.length,closed:this.closed};
    return ret;
  };

}

function sources(calls,hashes,notes,files) {
  assert.equal(calls.length,notes.length);
  return calls.map(({note,file,starts},i)=>{
    const [,on,off]=notes[i];
    assert.equal(file,files[i]);
    assert.ok(note.every((v,j)=>Math.abs(v-notes[i][j])<1e-7),String(i));
    assert.equal(starts.length,2,'expected one body and one release');
    const [body,release]=starts;
    assert.ok(Math.abs(body.at-on)<1e-7 && release.at>on && release.at<off);
    for(const s of starts) {
      assert.equal(s.original??s.restored?.file,file);
      assert.ok(s.rate===body.rate && s.rate>0 && s.offset>=0 && s.offset<s.frames/s.sampleRate);
      assert.ok(s.original || (s.restored && !s.loop));
      s.channelHashes=hashes[s.bufferID];
      assert.ok(s.channelHashes?.length);
      delete s.bufferID;
    }
    const period=body.loop?(body.loopEnd-body.loopStart)/body.rate:null;
    const firstWrap=body.loop?on+(body.loopEnd-body.offset)/body.rate:null;
    const exposure=body.loop?Math.max(0,release.at-firstWrap):0;
    const solo=notes.every(([,a,b],j)=>i===j || off<=a || on>=b);
    if(body.loop) assert.ok(period>0 && firstWrap>=on);
    else assert.ok(body.offset+(off-on)*body.rate<=body.frames/body.sampleRate+1e-4);
    return {i,file,on,off,solo,body,release,period,firstWrap,exposure,cycles:exposure?(exposure/period):0};
  });
}
async function observe(browser,mount,url,saved) {
  const page=await browser.newPage(), errors=[];
  page.on('pageerror',e=>errors.push(String(e)));
  page.on('request',r=>{
    const u=new URL(r.url());
    if(u.origin!==new URL(mount.base).origin && !['data:','blob:'].includes(u.protocol)) errors.push(u.origin);
  });
  try {
    await page.setViewport({width:1440,height:900});
    await page.evaluateOnNewDocument(()=>{
      window.requests=[];
      const send=Worker.prototype.postMessage;
      Worker.prototype.postMessage=function(message,...args) {
        if(message.config) {
          const row={id:message.id,config:structuredClone(message.config)};
          requests.push(row);
          const listen=({data})=>{
            if(data.id!==row.id) return;
            row.sha=data.result?.sha256;
            row.error=data.result?.error;
            this.removeEventListener('message',listen);
          };
          this.addEventListener('message',listen);
        }
        return send.call(this,message,...args);
      };
    });
    await page.goto(url,{timeout:90000});
    await page.waitForSelector('html:not(.loading) #preset',{timeout:90000});
    assert.equal(await page.$eval('#instrument',el=>el.value),'viol');
    assert.equal(await page.$eval('#take',el=>el.dataset.state==='sent'),saved);
    await page.evaluate(hook);
    await page.click('#play');
    await page.waitForFunction(()=>window.reading || requests.some(r=>r.error),{timeout:90000});
    const r=await page.evaluate(()=>({...window.reading,requests:window.requests}));
    assert.ok(r.closed && r.notes.length,JSON.stringify(r.requests));
    // Advance the read clock after the first scheduled calls. The actual
    // transport still schedules every key and ends via its own handler.
    await page.waitForFunction(()=>player.now>=.1 && calls.length>0,{timeout:15000});
    const {calls,live}=await page.evaluate(()=>{
      const live=window.calls.length;
      Object.defineProperty(player,'now',{value:player.length+2});
      player.tick();
      return {calls:window.calls,live};
    });
    r.live=live;
    assert.equal(calls.length,r.notes.length);
    for(const [i,{note,file}] of calls.entries()) {
      assert.ok(note.every((v,j)=>Math.abs(v-r.notes[i][j])<1e-7),String(i));
      assert.ok(mount.samples.has(file) && file.endsWith('.flac'),file);
    }
    r.files=calls.map(c=>c.file);

    r.strokes=sources(calls,await page.evaluate(()=>finishHashes()),r.notes,r.files);
    if(!saved) {
      assert.ok(r.sha && r.proposal && r.grips.length);
      r.config=r.requests.find(x=>x.sha===r.sha)?.config;
      assert.ok(r.config);
      await page.waitForSelector('#take[data-state="made"] #share',{visible:true,timeout:30000+r.length*1000});
      await page.click('#share');
      await page.waitForFunction(()=>document.querySelector('#link').value.includes('&p='));
      r.link=await page.$eval('#link',el=>el.value);
      assert.ok(r.link.startsWith(mount.base));
    } else {
      assert.equal(r.sha,undefined);
      assert.equal(r.rounds,1);
    }
    assert.deepEqual(errors,[]);
    return {...r,url};
  } finally {await page.close();}
}

// Use the same contact list and recorded sampler as the fresh page. Let
// the room and each release run across internal barlines before trimming.
async function render(browser,mount,fresh,{start,duration}) {
  const seconds=fresh.length+1.6;
  const page=await browser.newPage();
  try {
    await page.goto(mount.base+'checkpoint.json');
    await page.evaluate(hook);
    const audio=await page.evaluate(async({notes,sr,seconds,start,duration})=>{
      const {Keyboard}=await import('./audio.js');
      const c=new OfflineAudioContext(2,Math.round(sr*seconds),sr);
      const board=window.board=new Keyboard(c,'viol');
      await board.load(new Set(notes.map(n=>n[0])));
      const bus=c.createGain();
      bus.connect(board.input);
      const files=notes.map(n=>board.note(...n,bus));
      const b=await c.startRendering(), pcm=new Int16Array(2*b.length);
      const channels=[b.getChannelData(0),b.getChannelData(1)];
      let peak=0,power=0,side=0;
      for(let i=0;i<b.length;i++) {
        for(let ch=0;ch<2;ch++) {
          const x=channels[ch][i];
          peak=Math.max(peak,Math.abs(x));
          power+=x*x;
          pcm[2*i+ch]=Math.round(x*32767);
        }
        side+=(channels[0][i]-channels[1][i])**2;
      }
      const bytes=new Uint8Array(pcm.buffer,4*Math.round(start*sr),4*Math.round(duration*sr));
      let binary='';
      for(let i=0;i<bytes.length;i+=16384) binary+=String.fromCharCode(...bytes.subarray(i,i+16384));
      return {peak,rmsDb:10*Math.log10(power/pcm.length),sideDb:10*Math.log10(side/power),
        files,calls:window.calls,hashes:await finishHashes(),encoded:btoa(binary)};
    },{notes:fresh.notes,sr,seconds,start,duration});
    const {files,calls,hashes,encoded,...stats}=audio;
    stats.strokes=sources(calls,hashes,fresh.notes,files);
    if(fresh.files) assert.deepEqual(files,fresh.files);
    assert.ok(stats.peak<1 && stats.peak>.001 && Number.isFinite(stats.rmsDb));
    assert.ok(Number.isFinite(stats.sideDb));
    return {pcm:Buffer.from(encoded,'base64'),stats};
  } finally {await page.close();}
}

async function wav(name,pcm) {
  const h=Buffer.alloc(44);
  h.write('RIFF'); h.writeUInt32LE(36+pcm.length,4); h.write('WAVEfmt ',8);
  h.writeUInt32LE(16,16); h.writeUInt16LE(1,20); h.writeUInt16LE(2,22);
  h.writeUInt32LE(sr,24); h.writeUInt32LE(sr*4,28); h.writeUInt16LE(4,32); h.writeUInt16LE(16,34);
  h.write('data',36); h.writeUInt32LE(pcm.length,40);
  const bytes=Buffer.concat([h,pcm]);
  await emit(resolve(out,name+'.wav'),bytes);
  return {name,sha256:sha(bytes),pcmSHA256:sha(pcm),seconds:pcm.length/(4*sr)};
}

function difference(a,b) {
  assert.equal(a.length,b.length);
  let first=null,delta=0,maxLsb=0,changed=0;
  for(let i=0;i<a.length;i+=2) {
    const d=Math.abs(a.readInt16LE(i)-b.readInt16LE(i));
    if(d>1) first??=Math.floor(i/4)/sr;
    if(d) changed++;
    maxLsb=Math.max(maxLsb,d);
    delta+=d*d;
  }
  const deltaDb=delta ? 10*Math.log10(delta/(a.length/2*32768**2)) : null;
  return {first,deltaDb,maxLsb,changed};
}

// The second take begins after the complete control excerpt plus the pause.
// Fade only the last 120 ms of each excerpt. Neither take is normalized.
function fadeEnd(pcm) {
  const data=Buffer.from(pcm),count=data.length/4;
  const n=Math.round(sr*fade);
  for(let i=0;i<n;i++) for(const channel of [0,2]) {
    const j=(count-1-i)*4+channel;
    data.writeInt16LE(Math.round(data.readInt16LE(j)*i/(n-1)),j);
  }
  return data;
}

async function capture(browser,mounted,request,native) {
  const {name,seed,spec}=request;
  const url=playUrl(request,mounted.base);
  console.log('play',mounted.base,name,seed);
  const fresh=await observe(browser,mounted,url,false);
  for(const [k,v] of Object.entries(spec)) assert.deepEqual(fresh.config[k],v,k);
  assert.equal(fresh.seed,seed);
  assert.equal(fresh.notes.length,native.notes.length);
  assert.equal(fresh.bass.length,native.bass.length);
  const delta=Math.max(Math.abs(fresh.length-native.length),
    ...fresh.notes.flatMap((n,i)=>n.map((v,j)=>Math.abs(v-native.notes[i][j]))),
    ...fresh.bass.map((v,i)=>Math.abs(v-native.bass[i])));
  console.log('native delta',delta,'fingerprint',fresh.sha===native.sha256,
    'proposal',fresh.proposal===native.trace.proposalSHA256);
  assert.ok(delta<1e-7);
  const replay=await observe(browser,mounted,fresh.link,true);
  const tick=x=>Math.round(x*200)/200;
  assert.deepEqual(replay.notes,fresh.notes.map(([m,a,b,k])=>[m,tick(a),tick(b),k]));
  assert.deepEqual(replay.bass,fresh.bass.map(tick));
  assert.equal(replay.length,tick(fresh.length));
  assert.deepEqual(replay.files,fresh.files);
  for(const file of new Set(fresh.files))
    assert.equal(sha(await get(mounted.base,'recorded/viol/'+file)),mounted.samples.get(file));
  const {pcm,stats}=await render(browser,mounted,fresh,request);
  assert.equal(JSON.parse(await get(mounted.base,'checkpoint.json')).session,mounted.session);
  return {pcm,report:{fresh,replay,stats,delta,exact:fresh.sha===native.sha256,
    keyboardExact:fresh.proposal===native.trace.proposalSHA256}};
}
const players=[];
for(const [port,pin] of mounts) {
  const mounted=await mount(port);
  assert.equal(mounted.session,pin);
  players.push(mounted);
}
assert.deepEqual(players[0].modules,players[1].modules);
assert.equal(players[0].index,players[1].index);
const browser=await pup.launch({headless:true,pipe:true,executablePath:process.env.CHROME_PATH||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--mute-audio','--disable-background-networking','--disable-extensions',
    '--proxy-server=http://127.0.0.1:1','--proxy-bypass-list=127.0.0.1',
    '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1']});

const report={mounts,sr,fade,silence,advancedTransportClock:true,modules:players[0].modules,
  sustain:players[0].index,runs:[]};
try {
  for(const req of cases) {
    const {name,seed,start,duration}=req;
    const label=name+'-'+seed;
    const paths=[0,1].map(i=>label+'-'+mounts[i][0]);
    const data=[];
    for(const i of [0,1]) {
      const path=resolve(out,paths[i]+'.json');
      let run;
      try {
        const report=JSON.parse(await readFile(path,'utf8'));
        assert.equal(report.pin,players[i].session);
        const pcm=(await readFile(resolve(out,paths[i]+'.wav'))).subarray(44);
        assert.equal(sha(pcm),report.audio.pcmSHA256);
        run={pcm,report};
      } catch(e) {
        if(e.code!=='ENOENT') throw e;
        run=await capture(browser,players[i],req,i?req.trial:req.first);
        run.report.pin=players[i].session;
        run.report.audio=await wav(paths[i],run.pcm);
        await emit(path,JSON.stringify(run.report,null,1));
      }
      data.push(run);
    }
    const [a,b]=data;
    const changes=a.report.fresh.strokes.flatMap((x,i)=>{
      const y=b.report.fresh.strokes[i];
      if(x.on===y.on && x.off===y.off && x.file===y.file) return [];
      return [{i,first:[x.on,x.off,x.release.at,x.file],trial:[y.on,y.off,y.release.at,y.file]}];
    });
    const delta=difference(a.pcm,b.pcm);
    const pair=Buffer.concat([fadeEnd(a.pcm),Buffer.alloc(4*sr*silence),fadeEnd(b.pcm)]);
    const target=label+'-pair';
    try {await wav(target,pair);} catch(e) {
      if(e.code!=='EEXIST') throw e;
      assert.deepEqual((await readFile(resolve(out,target+'.wav'))).subarray(44),pair);
    }
    report.runs.push({label,start,duration,trialAt:duration+silence,delta,changes,
      target,sha256:sha(pair),paths,contacts:a.report.fresh.notes.length,
      exact:data.map(r=>r.report.exact),keyboardExact:data.map(r=>r.report.keyboardExact)});
    console.log(label,changes.length,'changes',delta);
  }
  const path=resolve(out,'summary.json'),data=JSON.stringify(report,null,2);
  try {await emit(path,data);} catch(e) {
    if(e.code!=='EEXIST') throw e;
    assert.equal(await readFile(path,'utf8'),data);
  }
} finally {await browser.close();}
