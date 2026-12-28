// node dev/practice/unisson_browser.mjs 8851
// node dev/practice/unisson_browser.mjs 8850 SESSION_PIN
// UNISSON_LISTEN=listen-written selects another sibling audition directory.
// Read unisson/listen-written/requests.json, each {name,url,start,duration} with a local path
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

const port=Number(process.argv[2]),trial=port===8850;
const controlPin='9e694d52ba34e1373d568c99e270f1c17ee79d7222d9a5e110f80a610a0d0a5f';
assert.ok([8851,8850].includes(port));
const pin=process.argv[3]||(!trial?controlPin:'');
assert.match(pin,/^[a-f0-9]{12,64}$/);
const location=process.env.UNISSON_LISTEN||'listen-written';
assert.match(location,/^listen(?:-[A-Za-z0-9_-]+)?$/);
const folder=resolve(root,'local/instrument_practice/unisson',location);
const out=resolve(folder,String(port));
const json=async path=>JSON.parse(await readFile(path,'utf8'));
const sha=x=>createHash('sha256').update(x).digest('hex');
const sr=44100,fade=.12,silence=.6;
const cases=await json(resolve(folder,'requests.json'));
assert.ok(Array.isArray(cases) && cases.length);
const paths=new Set();
for(const {name,url,start,duration} of cases) {
  assert.match(name,/^[A-Za-z0-9_-]+$/);
  for(const stem of [name,name+'-pair',name+'-matched']) {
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
  return {base,session:info.session,checkpoint:info.checkpoint,modules,samples,rows};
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
      // Listen at buffer-source creation as well as at the scheduler. The file
      // returned by note() alone cannot show that both voices actually started.
      let active;
      const start=AudioBufferSourceNode.prototype.start;
      AudioBufferSourceNode.prototype.start=function(at,...args) {
        if(active) {
          const file=[...active.ready].find(([,buffer])=>buffer===this.buffer)?.[0];
          active.starts.push({at:at-player.start,file,rate:this.playbackRate.value});
        }
        return start.call(this,at,...args);
      };
      Keyboard.prototype.note=function(m,on,off,tag,...rest) {
        if(!window.player || this!==player.instrument) return note.call(this,m,on,off,tag,...rest);
        const starts=[];
        active={starts,ready:this.strings.ready};
        try {
          const file=note.call(this,m,on,off,tag,...rest);
          calls.push({note:[m,on-player.start,off-player.start,tag],file,starts});
          return file;
        } finally { active=null; }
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
    r.starts=calls.map(({starts,file,note:[,on,off]})=>{
      assert.equal(starts.length,2,'one recorded attack and release per contact');
      assert.ok(Math.abs(starts[0].at-on)<1e-7 && starts[1].at>on && starts[1].at<off);
      assert.ok(starts.every(s=>s.file===file && s.rate===starts[0].rate && s.rate>0));
      return starts;
    });
    r.unissons=unissons(r,mount.rows);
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
  if (name==='canarie'||name==='loure') {
    assert.equal(fresh.config.form?.order.join(''),'AABB','Use the original written preset');
  }
  const params=new URLSearchParams(url.hash.slice(1));
  for(const [param,key] of [['e','florid'],['q','bpm'],['n','passes']])
    if(params.has(param)) assert.equal(fresh.config[key],Number(params.get(param)),key);
  const seconds=Math.max(fresh.length+1.6,(Math.round(sr*start)+Math.round(sr*duration))/sr);
  assert.ok(start<fresh.length && seconds<=fresh.length+4);
  console.log(port,name,'restore',fresh.notes.length,'contacts');
  const replay=await observe(browser,mount,fresh.link,true);
  const tick=x=>Math.round(x*200)/200;
  assert.deepEqual(replay.notes,fresh.notes.map(([m,a,b,k])=>[m,tick(a),tick(b),k]));
  assert.deepEqual(replay.bass,fresh.bass.map(tick));
  assert.equal(replay.length,tick(fresh.length));
  assert.deepEqual(replay.files,fresh.files);
  assert.deepEqual(replay.unissons,fresh.unissons.map(({on,off,voices,...rest})=>({
    ...rest,on:tick(on),off:tick(off),voices:voices.map(v=>({...v,off:tick(v.off)}))
  })));
  const packed=new URLSearchParams(new URL(fresh.link).hash.slice(1)).get('p');
  const version=Buffer.from(packed,'base64url')[0];
  assert.equal(version,fresh.notes.some(n=>n[3]>255)?3:2);
  if(trial) {
    const planned=fresh.grips.flatMap(g=>g.unisson?.strokes??[]);
    assert.equal(planned.length,fresh.unissons.length);
    for(const [i,{m,voices:[opened,stopped]}] of fresh.unissons.entries()) {
      const plan=planned[i];
      assert.deepEqual([stopped.file,opened.file],plan.files);
      assert.equal((stopped.tag>>4)&3,plan.layer);
      assert.equal((opened.tag>>4)&3,plan.layer);
      assert.equal(plan.explicitOpen,opened.recordedOpen===true);
      const calibration=mount.pairs[m+'/'+plan.layer];
      assert.deepEqual([stopped.sha256,opened.sha256],calibration.hashes);
    }
  }
  for(const file of new Set(fresh.files))
    assert.equal(sha(await get(mount.base,'recorded/viol/'+file)),mount.samples.get(file));
  const {pcm,stats}=await render(browser,mount,fresh,seconds);
  const voice={...await wav(name,pcm),...stats};
  assert.equal(JSON.parse(await get(mount.base,'checkpoint.json')).session,mount.session);
  return {pcm,report:{request,version,fresh,replay,voice}};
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

// Same sounding key and start, with independent releases and physical tags.
// Sorting equal onsets by pitch keeps both occurrences in the take format.
function unissons(reading,rows) {
  const result=[],seen=new Map(),tuning=[62,57,52,48,43,38];
  for(const [i,[m,on,off,tag]] of reading.notes.entries()) {
    const key=m+'@'+on;
    if(!seen.has(key)) seen.set(key,[]);
    seen.get(key).push({i,m,on,off,tag});
  }
  for(const group of seen.values()) {
    if(group.length===1) continue;
    assert.equal(group.length,2);
    const [{m,on}]=group;
    const voices=group.map(({i,off,tag})=>{
      const course=(tag>>1)&7,open=!!(tag&128),fret=m-tuning[course-1];
      assert.equal(open,fret===0);
      const file=reading.files[i],row=rows[m].find(r=>r.file===file);
      assert.ok(row && row.course===course && row.recordedCourse===course && row.fret===fret,file);
      if(m===62 || row.open!=null) assert.equal(row.open,open);
      const rate=reading.starts[i][0].rate;
      return {course,fret,tag,open,off,file,sha256:row.sha256,
        requestedLayer:['p','mf','f'][(tag>>4)&3],recordedLayer:row.layer,
        recordedOpen:row.open??null,hz:row.hz*rate,rate};
    }).sort((a,b)=>a.course-b.course);
    const [high,low]=voices;
    assert.ok(high.open && !low.open && low.course===high.course+1);
    assert.equal(high.tag&1,low.tag&1,'one bow direction');
    assert.notEqual(high.file,low.file);
    assert.notEqual(high.sha256,low.sha256);
    const cents=1200*Math.log2(high.hz/low.hz);
    assert.ok(Math.abs(cents)<.001,'two roots tuned to the same sounding pitch');
    result.push({m,on,off:Math.min(high.off,low.off),cents,voices});
  }
  return result;
}

function rmsDb(data,windows) {
  let energy=0,count=0;
  for(const [start,end] of windows) {
    for(let i=start*4;i<end*4;i+=2) {
      energy+=(data.readInt16LE(i)/32768)**2;
      count++;
    }
  }
  assert.ok(count && energy);
  return 10*Math.log10(energy/count);
}

function attenuate(pcm,db) {
  const gain=10**(db/20);
  assert.ok(gain>0 && gain<=1);
  const out=Buffer.alloc(pcm.length);
  for(let i=0;i<out.length;i+=2) out.writeInt16LE(Math.round(pcm.readInt16LE(i)*gain),i);
  return out;
}

// Secondary audition only. Estimate one scalar per side using just the
// coincident part of each two-string stroke. Omit lead-in, gaps between
// strokes, the unmatched end of either string, and the release tail.
async function match(run,before,after,padding) {
  const {start,duration}=run.request;
  const a=Math.round(start*sr),b=a+Math.round(duration*sr);
  const windows=run.fresh.unissons.map(({on,off})=>[
    Math.max(a,Math.round(sr*on)),Math.min(b,Math.round(sr*off))
  ]).filter(([lo,hi])=>lo<hi);
  assert.ok(windows.length,'unisson outside listening window');
  const first=windows[0][0],last=windows.at(-1)[1];
  const lo=Math.max(0,first-Math.round(.04*sr));
  const hi=Math.min(before.length/4,last+Math.round(.65*sr));
  const levels=[before,after].map(data=>rmsDb(data,windows));
  const gainDb=levels.map(db=>Math.min(...levels)-db);
  const excerpts=[before,after].map((data,i)=>{
    const x=attenuate(data.subarray(4*lo,4*hi),gainDb[i]);
    // A short linear fade over the start of the pre-roll avoids a cut click.
    const n=Math.min(first-lo,Math.round(.01*sr));
    for(let j=0;j<n;j++) for(const ch of [0,2]) {
      const at=4*j+ch;
      x.writeInt16LE(Math.round(x.readInt16LE(at)*j/n),at);
    }
    return fadeEnd(x);
  });
  const selected=windows.map(([u,v])=>[u-lo,v-lo]);
  const matchedDb=excerpts.map(data=>rmsDb(data,selected));
  assert.ok(Math.abs(matchedDb[0]-matchedDb[1])<.001);
  const residual=difference(...excerpts);
  const contacts=excerpts.map(data=>Buffer.concat(selected.map(([u,v])=>data.subarray(4*u,4*v))));
  const contactResidual=difference(...contacts);
  const pair=await wav(run.voice.name+'-matched',Buffer.concat([excerpts[0],padding,excerpts[1]]));
  return {start:lo/sr,end:hi/sr,windows:windows.map(w=>w.map(x=>x/sr)),
    levels,gainDb,matchedDb,residual,contactResidual,pair,trialStart:(hi-lo+padding.length/4)/sr};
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
  const before=await raw(resolve(folder,'8851'),control);
  const prior=windowPCM(before,run.request),after=windowPCM(pcm,run.request);
  const padding=Buffer.alloc(Math.round(sr*silence)*4);
  const pair=await wav(run.voice.name+'-pair',Buffer.concat([fadeEnd(prior),padding,fadeEnd(after)]));
  const trialStart=(prior.length+padding.length)/(4*sr);
  const diff=difference(prior,after);
  assert.equal(a.unissons.length,0,'unexpected control double unison');
  const matched=b.unissons.length?await match(run,before,pcm,padding):null;
  if(matched) {
    assert.ok(diff.first!=null && matched.residual.first!=null);
    console.log(run.request.name,'unissons',b.unissons.length,'gain dB',matched.gainDb,
      'matched trial at',matched.trialStart);
  }
  console.log(run.request.name,'window',diff,'trial starts',trialStart);
  return {controlSHA256:control.voice.sha256,trialSHA256:run.voice.sha256,
    removed:altered(a,b),added:altered(b,a),full:difference(before,pcm),window:diff,
    pair,trialStart,fade,silence,matched};
}

const mounted=await mount(port);
assert.ok(mounted.session.startsWith(pin),mounted.session);
const baseline=trial?await json(resolve(folder,'8851/report.json')):null;
if(trial) {
  assert.equal(baseline.session,controlPin);
  assert.notEqual(baseline.session,mounted.session);
  assert.equal(baseline.checkpoint,mounted.checkpoint);
  const oldSampler=baseline.modules['strings.js'],newSampler=mounted.modules['strings.js'];
  assert.notEqual(oldSampler,newSampler);
  assert.deepEqual({...baseline.modules,'strings.js':newSampler},mounted.modules);
  const sampler=await get(mounted.base,'strings.js');
  assert.ok(sampler.includes('unissonBalance(') && sha(sampler)===newSampler);
  const constants=sampler.toString().match(/^const unissonLevels = (.+);$/m);
  const table=await readFile(resolve(root,'pretrain/instrument_practice/unisson_levels.json'));
  mounted.pairs=JSON.parse(constants[1]);
  mounted.table=sha(table);
  assert.deepEqual(mounted.pairs,JSON.parse(table).pairs);
  const helper=await readFile(new URL('./unisson_balance.js',import.meta.url),'utf8');
  const restored=sampler.toString().replace(constants[0]+'\n'+helper+'\n','')
    .replace('\n    unissonBalance.call(this, bus, contact, key, tag, on, row);','');
  assert.equal(sha(restored),oldSampler,'unrelated sampler changes');
  assert.deepEqual(baseline.runs.map(r=>r.request),cases);
} else assert.equal(mounted.session,controlPin);
const report={port,session:mounted.session,checkpoint:mounted.checkpoint,modules:mounted.modules,
  baseline:baseline?.session,table:mounted.table,pairs:mounted.pairs,sr,advancedTransportClock:true,runs:[]};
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
    report.runs.push(run);
    console.log(run.voice);
  }
  if(trial) assert.ok(report.runs.some(r=>r.comparison.matched),'no equal-pitch pairs played');
  await writeFile(resolve(out,'report.json'),JSON.stringify(report,null,2)+'\n',{flag:'wx'});
} finally {await browser.close();}
