// node dev/practice/second_browser.mjs 8852
// node dev/practice/second_browser.mjs 8851 SESSION_PIN
// Read listen/requests.json, each {name,url,start,duration} with a local path
// and times in seconds. Keep the complete original-gain renders. Extract the
// audition windows only after the sampler, room and compressor have run.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {mkdir,readFile,writeFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';

const root=fileURLToPath(new URL('../../',import.meta.url));
const site=process.env.CONTINUONET_SITE||resolve(root,'../cbassuarez.github.io');
const pup=createRequire(resolve(site,'package.json'))('puppeteer-core');

const port=Number(process.argv[2]),trial=port===8851;
const controlPin='9af505def9f21c73889db3396d6d067ca532d7cc8330d81f796f85a35cf6f093';
assert.ok([8852,8851].includes(port));
const pin=process.argv[3]||(!trial?controlPin:'');
assert.match(pin,/^[a-f0-9]{12,64}$/);
const folder=resolve(root,'local/instrument_practice/second/listen');
const out=resolve(folder,String(port));
const json=async path=>JSON.parse(await readFile(path,'utf8'));
const sha=x=>createHash('sha256').update(x).digest('hex');
const sr=44100,fade=.12,silence=.6;
const cases=await json(resolve(folder,'requests.json'));
assert.ok(Array.isArray(cases) && cases.length);
const paths=new Set();
for(const {name,url,start,duration} of cases) {
  assert.match(name,/^[A-Za-z0-9_-]+$/);
  for(const stem of [name,name+'-pair']) {
    assert.ok(!paths.has(stem),stem);
    paths.add(stem);
  }
  const u=new URL(url,'http://127.0.0.1');
  assert.ok(url.startsWith('/labs/continuonet/?') && u.pathname==='/labs/continuonet/');
  assert.match(u.searchParams.get('seed'),/^\d+$/);
  const params=new URLSearchParams(u.hash.slice(1));
  assert.equal(params.get('i'),'viol');
  assert.ok(!params.has('p'));
  assert.ok(Number.isFinite(start) && start>=0 && Number.isFinite(duration) && duration>fade);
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
  const samples=new Map(Object.values(JSON.parse(bank).notes).flat().map(r=>[r.file,r.sha256]));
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
  return {base,session:info.session,checkpoint:info.checkpoint,modules,samples};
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
    await page.evaluate(async()=>{
      const {Performance,Keyboard}=await import('./audio.js');
      const add=Performance.prototype.add,note=Keyboard.prototype.note;
      window.calls=[];
      Keyboard.prototype.note=function(m,on,off,tag,...rest) {
        const file=note.call(this,m,on,off,tag,...rest);
        if(window.player && this===player.instrument)
          calls.push({note:[m,on-player.start,off-player.start,tag],file});
        return file;
      };
      Performance.prototype.add=function(r,...args) {
        window.player=this;
        const ret=add.call(this,r,...args);
        window.reading={sha:r.sha256,seed:r.seed,proposal:r.trace?.proposalSHA256,grips:r.trace?.grips,
          rounds:r.rounds,notes:structuredClone(this.notes),bass:this.bass.map(b=>b[0]),
          length:this.length,closed:this.closed};
        return ret;
      };
    });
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
    const audio=await page.evaluate(async({notes,sr,seconds})=>{
      const {Keyboard}=await import('./audio.js');
      const c=new OfflineAudioContext(2,Math.round(sr*seconds),sr);
      const board=new Keyboard(c,'viol');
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
        files,encoded:btoa(binary)};
    },{notes:fresh.notes,sr,seconds});
    const {files,encoded,...stats}=audio;
    assert.deepEqual(files,fresh.files);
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
  await writeFile(resolve(out,name+'.wav'),bytes,{flag:'wx'});
  return {name,sha256:sha(bytes),pcmSHA256:sha(pcm),seconds:pcm.length/(4*sr)};
}

async function perform(browser,mount,request) {
  const {name,start,duration}=request;
  const url=new URL(request.url,mount.base);
  assert.equal(url.origin,new URL(mount.base).origin);
  console.log(port,name,'play',url.href);
  const fresh=await observe(browser,mount,url.href,false);
  assert.equal(fresh.seed,Number(url.searchParams.get('seed')));
  assert.equal(fresh.config.instrument,'viol');
  const params=new URLSearchParams(url.hash.slice(1));
  for(const [param,key] of [['e','florid'],['q','bpm'],['n','passes']])
    if(params.has(param)) assert.equal(fresh.config[key],Number(params.get(param)),key);
  const seconds=Math.max(fresh.length+1.6,(Math.round(sr*start)+Math.round(sr*duration))/sr);
  assert.ok(start<fresh.length && seconds<=fresh.length+2);
  console.log(port,name,'restore',fresh.notes.length,'contacts');
  const replay=await observe(browser,mount,fresh.link,true);
  const tick=x=>Math.round(x*200)/200;
  assert.deepEqual(replay.notes,fresh.notes.map(([m,a,b,k])=>[m,tick(a),tick(b),k]));
  assert.deepEqual(replay.bass,fresh.bass.map(tick));
  assert.equal(replay.length,tick(fresh.length));
  assert.deepEqual(replay.files,fresh.files);
  for(const file of new Set(fresh.files))
    assert.equal(sha(await get(mount.base,'recorded/viol/'+file)),mount.samples.get(file));
  const {pcm,stats}=await render(browser,mount,fresh,seconds);
  const voice={...await wav(name,pcm),...stats};
  assert.equal(JSON.parse(await get(mount.base,'checkpoint.json')).session,mount.session);
  return {pcm,report:{request,fresh,replay,voice}};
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

async function raw(dir,run) {
  const bytes=await readFile(resolve(dir,run.voice.name+'.wav'));
  assert.equal(sha(bytes),run.voice.sha256);
  assert.equal(bytes.readUInt32LE(24),sr);
  assert.equal(bytes.length,44+4*Math.round(sr*run.voice.seconds));
  const pcm=bytes.subarray(44);
  if(run.voice.pcmSHA256) assert.equal(sha(pcm),run.voice.pcmSHA256);
  return pcm;
}

// A repeated control tests the sampler and the saved contact schedule before
// attributing differences to the new model. Web Audio can differ by 1 LSB.
async function previous(run,pcm) {
  const dir=resolve(root,'local/instrument_practice/inside/strozzi/8852');
  const old=await json(resolve(dir,'report.json'));
  assert.equal(old.session,mounted.session);
  assert.deepEqual(old.modules,mounted.modules);
  const ref=old.runs.find(x=>x.voice.name===run.voice.name);
  for(const key of ['config','proposal','seed','sha','length','notes','bass','files'])
    assert.deepEqual(ref.fresh[key],run.fresh[key],key);
  const diff=difference(await raw(dir,ref),pcm);
  assert.ok(diff.maxLsb<=1 && (diff.deltaDb===null || diff.deltaDb< -115),JSON.stringify(diff));
  return {sha256:ref.voice.sha256,...diff};
}

function altered(from,to) {
  const list=r=>r.notes.map((note,i)=>({note,file:r.files[i]}));
  const remaining=list(to).map(x=>JSON.stringify(x));
  return list(from).filter(contact=>{
    const i=remaining.indexOf(JSON.stringify(contact));
    if(i<0) return true;
    remaining.splice(i,1);
    return false;
  });
}

async function compare(control,run,pcm) {
  assert.deepEqual(control.request,run.request);
  const a=control.fresh,b=run.fresh;
  for(const key of ['config','seed','proposal','bass','length']) assert.deepEqual(a[key],b[key],key);
  const before=await raw(resolve(folder,'8852'),control);
  const prior=windowPCM(before,run.request),after=windowPCM(pcm,run.request);
  const padding=Buffer.alloc(Math.round(sr*silence)*4);
  const pair=await wav(run.voice.name+'-pair',Buffer.concat([fadeEnd(prior),padding,fadeEnd(after)]));
  const trialStart=(prior.length+padding.length)/(4*sr);
  const diff=difference(prior,after);
  console.log(run.request.name,'window',diff,'trial starts',trialStart);
  return {controlSHA256:control.voice.sha256,trialSHA256:run.voice.sha256,
    removed:altered(a,b),added:altered(b,a),full:difference(before,pcm),window:diff,
    pair,trialStart,fade,silence};
}

const mounted=await mount(port);
assert.ok(mounted.session.startsWith(pin),mounted.session);
const baseline=trial?await json(resolve(folder,'8852/report.json')):null;
if(trial) {
  assert.equal(baseline.session,controlPin);
  assert.notEqual(baseline.session,mounted.session);
  assert.equal(baseline.checkpoint,mounted.checkpoint);
  assert.deepEqual(baseline.modules,mounted.modules);
  assert.deepEqual(baseline.runs.map(r=>r.request),cases);
} else assert.equal(mounted.session,controlPin);
const report={port,session:mounted.session,checkpoint:mounted.checkpoint,modules:mounted.modules,
  baseline:baseline?.session,sr,advancedTransportClock:true,runs:[]};
await mkdir(out);
const browser=await pup.launch({headless:true,pipe:true,executablePath:process.env.CHROME_PATH||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--mute-audio','--disable-background-networking','--disable-extensions',
    '--proxy-server=http://127.0.0.1:1','--proxy-bypass-list=127.0.0.1',
    '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1']});
try {
  for(const [index,request] of cases.entries()) {
    const {pcm,report:run}=await perform(browser,mounted,request);
    if(trial) run.comparison=await compare(baseline.runs[index],run,pcm);
    else if(request.name==='strozzi') run.previous=await previous(run,pcm);
    report.runs.push(run);
    console.log(run.voice,run.previous??'');
  }
  await writeFile(resolve(out,'report.json'),JSON.stringify(report,null,2)+'\n',{flag:'wx'});
} finally {await browser.close();}
