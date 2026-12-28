// Opt-in local test. Baseline: node dev/practice/sustain_browser.mjs 8855
// Trial: node dev/practice/sustain_browser.mjs PORT SESSION_PIN
// Optional: append --diagnostics for separate offline short-contact and
// Passamezzo checks on both mounts, or --compare for local WAV analysis.
// Capture original Play, reopened take and the same notes through the room.
// Only the local worker and assets are used. Existing captures are retained.
import {PRESETS} from './presets.js';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {mkdir,readFile,writeFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';

const root=fileURLToPath(new URL('../../',import.meta.url));
const site=process.env.CONTINUONET_SITE||resolve(root,'../cbassuarez.github.io');
const pup=createRequire(resolve(site,'package.json'))('puppeteer-core');


const port=Number(process.argv[2]),trial=port!==8855;
const controlPin='bd7d67e0fbf3eab281d61f8a87f643f431371cec6f7a8cbd9160181ae065b25f';
assert.ok(port===8855 || Number.isInteger(port) && port>8859 && port<65536);
const pin=trial?process.argv[3]:controlPin;
assert.match(pin,/^[a-f0-9]{12,64}$/);
const folder=resolve(root,'local/instrument_practice/sustain/listen');
const out=resolve(folder,String(port));
const json=async path=>JSON.parse(await readFile(path,'utf8'));
const sha=x=>createHash('sha256').update(x).digest('hex');
const sr=44100,fade=.12,silence=.6;

function request(name,{k,m,b},q,s,level) {
  const p=new URLSearchParams({k,m,n:1,s,b,i:'viol',g:'air',r:'italian',q,c:'italian',t:'micro'});
  if(level) p.set('e',level);
  else p.set('o',0);
  return {name,url:'/labs/continuonet/?seed='+s+'#'+p};
}
function preset(name,title,q) {
  const p=Object.values(PRESETS).flat().find(p=>p.name===title);
  return request(name,p,q,71102,.5);
}
const cases=[
  preset('leonarda','Isabella Leonarda, Sonata duodecima',58),
  preset('romanesca','Romanesca',100),
  request('d2',{k:'Dm',m:'4/4',b:'D2*4 | '.repeat(3)+'D2*4'},62,73400,0)
];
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
  let sustain;
  if(port!==8855) {
    const data=await get(base,'recorded/viol/sustain.json');
    assert.equal(sha(data),info.sustain);
    sustain=JSON.parse(data);
    assert.equal(sha(await get(base,'recorded/viol/sustain.wav')),sustain.audio);
    for(const [file,digest] of samples) assert.equal(sustain.files[file].sample,digest);
  }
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
      assert.ok(s.original || (trial && s.restored && !s.loop));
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
async function render(browser,mount,fresh,seconds) {
  const page=await browser.newPage();
  try {
    await page.goto(mount.base+'checkpoint.json');
    await page.evaluate(hook);
    const audio=await page.evaluate(async({notes,sr,seconds})=>{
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
      const bytes=new Uint8Array(pcm.buffer);
      let binary='';
      for(let i=0;i<bytes.length;i+=16384) binary+=String.fromCharCode(...bytes.subarray(i,i+16384));
      return {peak,rmsDb:10*Math.log10(power/pcm.length),sideDb:10*Math.log10(side/power),
        files,calls:window.calls,hashes:await finishHashes(),encoded:btoa(binary)};
    },{notes:fresh.notes,sr,seconds});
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



async function perform(browser,mount,request) {
  const {name}=request;
  const url=new URL(request.url,mount.base);
  assert.equal(url.origin,new URL(mount.base).origin);
  console.log(port,name,'play',url.href);
  const fresh=await observe(browser,mount,url.href,false);
  assert.equal(fresh.seed,Number(url.searchParams.get('seed')));
  assert.equal(fresh.config.instrument,'viol');

  const params=new URLSearchParams(url.hash.slice(1));
  for(const [param,key] of [['e','florid'],['q','bpm'],['n','passes']])
    assert.equal(fresh.config[key],Number(params.get(param)),key);
  const seconds=fresh.length+1.6;
  console.log(port,name,'restore',fresh.notes.length,'contacts');
  const replay=await observe(browser,mount,fresh.link,true);
  const tick=x=>Math.round(x*200)/200;
  assert.deepEqual(replay.notes,fresh.notes.map(([m,a,b,k])=>[m,tick(a),tick(b),k]));
  assert.deepEqual(replay.bass,fresh.bass.map(tick));
  assert.equal(replay.length,tick(fresh.length));
  assert.deepEqual(replay.files,fresh.files);

  const packed=new URLSearchParams(new URL(fresh.link).hash.slice(1)).get('p');
  const version=Buffer.from(packed,'base64url')[0];
  assert.equal(version,fresh.notes.some(n=>n[3]>255)?3:2);

  for(const file of new Set(fresh.files))
    assert.equal(sha(await get(mount.base,'recorded/viol/'+file)),mount.samples.get(file));
  const {pcm,stats}=await render(browser,mount,fresh,seconds);
  const voice={...await wav(name,pcm),...stats};
  assert.equal(JSON.parse(await get(mount.base,'checkpoint.json')).session,mount.session);
  return {pcm,report:{request,version,fresh,replay,voice}};
}


const mode=process.argv[4]??'play';
assert.ok(mode==='play'||trial && ['--diagnostics','--compare'].includes(mode));
const baseline=trial?await json(resolve(folder,'8855/report.json')):null;
async function emit(path,data) {
  try {
    await writeFile(path,data,{flag:'wx'});
  } catch(e) {
    if(e.code!=='EEXIST' || mode!=='--compare') throw e;
    assert.equal(sha(await readFile(path)),sha(data),'existing comparison differs: '+path);
  }
}
const save=(name,data)=>emit(resolve(out,name+'.json'),JSON.stringify(data,null,2)+'\n');
if(mode==='--compare') {
  await compare();
  process.exit(0);
}
const mounted=await mount(port);
assert.ok(mounted.session.startsWith(pin));
if (trial) {
  assert.equal(baseline.session,controlPin);
  assert.deepEqual(baseline.runs.map(r=>r.request),cases);
  for(const k of ['bank','take.js','script.js'])
    assert.equal(baseline.modules[k],mounted.modules[k]);
  const audio=(await get(mounted.base,'audio.js')).toString()
    .replace('bus = this.input, savedSpan) {','bus = this.input) {')
    .replace('bus, octave, savedSpan);','bus, octave);')
    .replace('off, octave, this.bus, (Math.round(off*200)-Math.round(on*200))/200);','off, octave, this.bus);');
  assert.equal(sha(audio),baseline.modules['audio.js']);
}
const report={port,session:mounted.session,checkpoint:mounted.checkpoint,modules:mounted.modules,
  sr,advancedTransportClock:true,runs:[],index:mounted.index,sidecar:mounted.sustain?.audio};
await mkdir(out,{recursive:true});
const browser=await pup.launch({headless:true,pipe:true,executablePath:process.env.CHROME_PATH||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--mute-audio','--disable-background-networking','--disable-extensions',
    '--proxy-server=http://127.0.0.1:1','--proxy-bypass-list=127.0.0.1',
    '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1']});
try {
  if(mode==='--diagnostics') await diagnostics(browser);
  else for(const request of cases) {

    const prior=await json(resolve(out,request.name+'.json')).catch(e=>{if(e.code!=='ENOENT') throw e;});
    let run;
    if(prior) {
      assert.equal(prior.session,mounted.session);
      assert.deepEqual(prior.request,request);
      await raw(out,prior);
      run=prior;
    } else {
      ({report:run}=await perform(browser,mounted,request));
      run.session=mounted.session;
      await save(request.name,run);
    }
    report.runs.push(run);
    const wraps=run.fresh.strokes.filter(s=>s.solo && s.exposure>0);
    console.log(request.name,run.fresh.sha,run.voice.rmsDb,'solo wraps',wraps.map(s=>[s.i,s.exposure]));
  }
} finally {await browser.close();}
if(mode==='play') await save('report',report);
async function raw(dir,run) {
  const bytes=await readFile(resolve(dir,run.voice.name+'.wav'));
  assert.equal(sha(bytes),run.voice.sha256);
  assert.equal(bytes.readUInt32LE(24),sr);
  assert.equal(bytes.length,44+4*Math.round(sr*run.voice.seconds));
  const pcm=bytes.subarray(44);
  if(run.voice.pcmSHA256) assert.equal(sha(pcm),run.voice.pcmSHA256);
  return pcm;
}

// Two extra sampler checks, outside the three fresh Play pairs. Keep the
// six short contacts' pitches, tags and durations, separating their onsets
// by 1.5 s. Passamezzo keeps the original timing of its first two strokes.
async function diagnostics(browser) {
  const control=await mount(8855);
  assert.equal(control.session,controlPin);
  assert.deepEqual(control.modules,baseline.modules);
  const inventory=await json(resolve(folder,'../inventory/native.json'));
  assert.equal(inventory.session,controlPin);
  const pass=inventory.cases.find(c=>c.name==='Passamezzo antico');
  assert.equal(pass.seed,71102);
  const contacts=baseline.runs.flatMap(r=>r.fresh.strokes.filter(x=>x.off-x.on<1)
    .map(({i,file})=>({name:r.request.name,i,file,n:r.fresh.notes[i]})));
  assert.equal(contacts.length,6);
  const short={name:'short',contacts,files:contacts.map(c=>c.file),
    notes:contacts.map(({n:[m,a,b,k]},i)=>[m,1.5*i,1.5*i+(b-a),k])};
  const passamezzo={name:'passamezzo',seed:pass.seed,sha:pass.sha256,notes:pass.notes.slice(0,2)};
  for(const [id,m] of [[8855,control],[port,mounted]]) {
    for(const item of [short,passamezzo]) {
      const name=item.name+'-'+id;
      const {pcm,stats}=await render(browser,m,item,item.notes.at(-1)[2]+1.6);
      if(item===passamezzo) assert.equal(stats.strokes[0].file,'viol-ordsulE-Fs3-mp.flac');
      for(const file of new Set(stats.strokes.map(s=>s.file)))
        assert.equal(sha(await get(m.base,'recorded/viol/'+file)),m.samples.get(file));
      const voice={...await wav(name,pcm),...stats};
      await save(name,{session:m.session,item,voice});
      console.log(name,voice.sha256,voice.rmsDb);
    }
  }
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
function windowPCM(pcm,{start,duration}) {
  const first=Math.round(sr*start),count=Math.round(sr*duration);
  const data=pcm.subarray(first*4,(first+count)*4);
  assert.equal(data.length,count*4);
  return data;
}

function fadeEnd(pcm) {
  const data=Buffer.from(pcm),count=data.length/4;
  const n=Math.round(sr*fade);
  for(let i=0;i<n;i++) for(const channel of [0,2]) {
    const j=(count-1-i)*4+channel;
    data.writeInt16LE(Math.round(data.readInt16LE(j)*i/(n-1)),j);
  }
  return data;
}


// Compare the sounding clip at its former wrap interval. Fractional delay
// matters, especially on rich upper partials. This is a waveform diagnostic,
// not a claim about a listener's preference or audibility threshold.
function periodicity(pcm,{firstWrap,period,release}) {
  const start=Math.ceil(sr*(firstWrap+.005)),end=Math.floor(sr*(release.at-.005));
  if(end-start<sr*.1) return null;
  const step=period*sr,n=Math.floor(step),f=step-n;
  let xy=0,xx=0,yy=0;
  for(let i=start;i<end;i++) for(const c of [0,2]) {
    const k=i*4+c,prev=(i-n)*4+c;
    const x=pcm.readInt16LE(k);
    const y=(1-f)*pcm.readInt16LE(prev)+f*pcm.readInt16LE(prev-4);
    xy+=x*y; xx+=x*x; yy+=y*y;
  }
  return xy/Math.sqrt(xx*yy);
}

function rms(pcm) {
  let power=0;
  for(let i=0;i<pcm.length;i+=2) power+=pcm.readInt16LE(i)**2;
  return power?10*Math.log10(power/(pcm.length/2*32768**2)):null;
}

function level(a,b,start,end) {
  const excerpt=pcm=>pcm.subarray(Math.round(start*sr)*4,Math.round(end*sr)*4);
  const x=excerpt(a),y=excerpt(b),before=rms(x),after=rms(y);
  return {start,end,before,after,changeDb:after-before,...difference(x,y)};
}

function sameStart(a,b) {
  const {at:x,...left}=a,{at:y,...right}=b;
  assert.ok(Math.abs(x-y)<1e-7);
  assert.deepEqual(left,right);
}

function verify(a,b) {
  for(const k of ['i','file','on','off','solo']) assert.deepEqual(a[k],b[k]);
  for(const part of ['body','release']) {
    const x=a[part],y=b[part];
    assert.ok(Math.abs(x.at-y.at)<1e-7);
    assert.equal(x.rate,y.rate);
    assert.equal(x.sampleRate,y.sampleRate);
    if(!a.body.loop) sameStart(x,y);
  }
  assert.equal(a.body.offset,b.body.offset);
  if(!a.body.loop) return;
  assert.ok(!b.body.loop && !b.release.loop);
  const info=b.body.restored;
  assert.ok(info && info.file===a.file);
  assert.deepEqual(b.release.restored,info);
  assert.deepEqual(b.body.channelHashes,b.release.channelHashes);
  assert.notDeepEqual(a.body.channelHashes,b.body.channelHashes);
  assert.equal(b.body.frames,a.body.frames+Math.round(info.extension*b.body.sampleRate));
  assert.ok(info.extension>=0 && info.extension<a.exposure*a.body.rate+.055*a.body.rate);
}

function signatures(a,b) {
  const summaries={contacts:a.strokes.length,unchanged:0,subsecond:0,raw:0,extended:0};
  assert.equal(a.strokes.length,b.strokes.length);
  for(const x of a.strokes) {
    const y=b.strokes[x.i];
    verify(x,y);
    if(x.body.loop) summaries[y.body.restored.extension?'extended':'raw']++;
    else {
      summaries.unchanged++;
      if(x.off-x.on<1) summaries.subsecond++;
    }
  }
  return summaries;
}

function records(before,after) {
  for(const mode of ['fresh','replay']) {
    for(const k of ['config','seed','sha','proposal','grips','notes','bass','length','files'])
      assert.deepEqual(before[mode][k],after[mode][k]);
    for(const r of [before,after]) if(mode==='fresh')
      for(const x of r.fresh.strokes) {
        const y=r.voice.strokes[x.i];
        assert.equal(x.file,y.file);
        if(x.body.sampleRate===y.body.sampleRate) {
          sameStart(x.body,y.body);
          sameStart(x.release,y.release);
        }
      }
  }
  assert.equal(before.fresh.link.split('#')[1],after.fresh.link.split('#')[1]);
  const checks=Object.fromEntries(['fresh','replay','voice'].map(k=>[k,signatures(before[k],after[k])]));
  assert.deepEqual(checks.fresh,checks.voice);
  return checks;
}

function measure(x,y,a,b) {
  const {i,on,off,file,firstWrap,period,exposure,release}=x;
  const {extension,seam,width}=y.body.restored;
  return {i,file,on,off,firstWrap,period,exposure,extension,seam,width,
    tailOffsetChangeMs:1000*(y.release.offset-x.release.offset-extension),
    attack:level(a,b,on,on+.15),
    late:level(a,b,release.at-.4,release.at),
    crossfade:level(a,b,release.at,off),
    followingMix:level(a,b,off,off+.25),
    whole:level(a,b,on,off),
    correlation:[periodicity(a,x),periodicity(b,x)]};
}

function phrase(pcm,window) {
  const data=fadeEnd(windowPCM(pcm,window));
  if(window.start) {
    const n=Math.round(.025*sr);
    for(let i=0;i<n;i++) for(const c of [0,2]) {
      const j=i*4+c;
      data.writeInt16LE(Math.round(data.readInt16LE(j)*i/(n-1)),j);
    }
  }
  return data;
}

async function paired(name,old,fresh,oldDir) {
  const a=await raw(oldDir,old),b=await raw(out,fresh);
  const checks=old.fresh?records(old,fresh):{voice:signatures(old.voice,fresh.voice)};
  const residual=difference(a,b);
  if(name==='short') {
    assert.equal(checks.voice.unchanged,6);
    assert.ok(residual.maxLsb<=1 && (residual.deltaDb??-Infinity)<-115);
    console.log(name,residual);
    return {name,checks,residual};
  }
  const wraps=old.voice.strokes.filter(s=>s.body.loop);
  const target=wraps.filter(s=>s.solo).sort((x,y)=>y.exposure-x.exposure)[0];
  const metrics=wraps.map(x=>measure(x,fresh.voice.strokes[x.i],a,b));
  const start=Math.max(0,target.on-.35),duration=target.off+1.2-start;
  const window={start,duration},pause=Buffer.alloc(4*Math.round(silence*sr));
  const clip=Buffer.concat([phrase(a,window),pause,phrase(b,window)]);
  const pair=name+'-8855-then-'+port;
  const audition={...await wav(pair,clip),...window,
    trialAt:(pause.length/4+Math.round(duration*sr))/sr,fadeIn:start ? .025 : 0,fadeOut:fade};
  const chosen=metrics.find(x=>x.i===target.i);
  console.log(name,chosen.i,'correlation',chosen.correlation,'late',chosen.late.changeDb,
    'join',chosen.crossfade.changeDb,'following',chosen.followingMix.changeDb,'onset LSB',chosen.attack.maxLsb);
  return {name,checks,residual,target:target.i,metrics,audition};
}

async function compare() {
  assert.equal(baseline.session,controlPin);
  const candidate=await json(resolve(out,'report.json'));
  assert.ok(candidate.session.startsWith(pin));
  const results=[];
  for(const [j,{name}] of cases.entries()) {
    const a=baseline.runs[j],b=candidate.runs[j];
    assert.deepEqual(a.request,b.request);
    assert.equal(name,a.request.name);
    results.push(await paired(name,a,b,resolve(folder,'8855')));
  }
  for(const name of ['short','passamezzo']) {
    const hasDiagnostics=await readFile(resolve(out,name+'-'+port+'.json')).catch(e=>{
      if(e.code!=='ENOENT') throw e;
    });
    if(!hasDiagnostics) continue;
    const a=await json(resolve(out,name+'-8855.json')),b=await json(resolve(out,name+'-'+port+'.json'));
    assert.equal(a.session,controlPin);
    assert.equal(b.session,candidate.session);
    assert.deepEqual(a.item,b.item);
    results.push(await paired(name,a,b,out));
  }
  await save('comparison',{sessions:[controlPin,candidate.session],sr,silence,results});
  const labels={leonarda:'Isabella Leonarda, Sonata duodecima',romanesca:'Romanesca',
    d2:'Repeated D2 exercise',passamezzo:'Passamezzo antico, two opening strokes'};
  const lines=['# Sustained viol comparisons','',
    'Each WAV plays 8855 first, then the trial after 600 ms of silence. Both excerpts use the original room and gain. Only the edges fade.',
    '', 'The links open the local player. Play uses the listed seed. Saved reopens the quantized take.',''];
  for(const x of results.filter(x=>x.audition)) {
    const clip=x.audition,t=x.metrics.find(m=>m.i===x.target);
    lines.push('## '+labels[x.name],'',
      '[Control then trial]('+clip.name+'.wav) · Trial begins at '+clip.trialAt.toFixed(3)+' s.','',
      'The excerpt starts at '+clip.start.toFixed(3)+' s. Contact '+(x.target+1)+' runs from '+
      t.on.toFixed(3)+' to '+t.off.toFixed(3)+' s in the full reading. The control first loops at '+
      t.firstWrap.toFixed(3)+' s.','');
    if(x.name==='passamezzo') {
      lines.push('This sampler check uses the first two contacts from the native schedule for seed 71102. It has no separate Play link.','');
      continue;
    }
    for(const report of [baseline,candidate]) {
      const r=report.runs.find(run=>run.request.name===x.name).fresh;
      lines.push('- '+report.port+' [Play]('+r.url+') · [Saved]('+r.link+')');
    }
    lines.push('');
  }
  await emit(resolve(out,'urls.md'),lines.join('\n'));
}
