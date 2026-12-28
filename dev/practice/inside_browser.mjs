// node dev/practice/inside_browser.mjs 8854
// node dev/practice/inside_browser.mjs 8852 SESSION_PIN
// Append strozzi to each invocation for the 1659 opening bass reduction.
// Append first for seed 96136 with a pre-existing late return in each case.
// Actual Play and saved replay, with a recorded stereo render of the Play
// contacts, comparing an upper-string rejoin over an unchanged lower course.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {mkdir,readFile,writeFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {gunzipSync} from 'node:zlib';

const root=fileURLToPath(new URL('../../',import.meta.url));
const site=process.env.CONTINUONET_SITE||resolve(root,'../cbassuarez.github.io');
const pup=createRequire(resolve(site,'package.json'))('puppeteer-core');

const port=Number(process.argv[2]), trial=port===8852;
assert.ok([8854,8852].includes(port));
const pin=process.argv[3]||(!trial?'26f33c979868':'');
assert.match(pin,/^[a-f0-9]{12,64}$/);
const preset=process.argv[4]==='strozzi';
const first=process.argv[4]==='first';
assert.ok(!process.argv[4] || preset || first);
const local=resolve(root,'local/instrument_practice/inside');
const folder=resolve(local,process.argv[4]||'.');
const out=resolve(folder,String(port));
const sha=x=>createHash('sha256').update(x).digest('hex');
const sr=44100;
const seed=preset?71102:first?96136:96144;
const title='Barbara Strozzi, Lagrime mie';
async function strozzi() {
  const catalog=await readFile(new URL('./presets.js',import.meta.url));
  const {PRESETS}=await import('data:text/javascript;base64,'+catalog.toString('base64'));
  const p=Object.values(PRESETS).flat().find(item=>item.name===title);
  const gzip=await readFile(resolve(local,'catalog/plain.jsonl.gz'));
  const saved=gunzipSync(gzip).toString().trim().split('\n').filter(line=>line.includes(title))
    .map(line=>JSON.parse(line)).find(row=>row.name===title && row.spec.seed===seed && row.spec.florid===.75);
  const {spec:config,result}=saved;
  const params={k:p.k,m:p.m,n:p.n,s:seed,b:p.b,i:'viol',q:p.q,g:p.g,r:p.r,
    e:.75,c:config.closing,t:config.timing};
  assert.equal(params.k,'Em');
  assert.equal(params.q,48);
  return {name:'strozzi',params,config,result,source:p.sourceUrl};
}
const cases=preset?[await strozzi()]:[
  ['whole','C3:53*8 | G2:7*2 C3*2',4,60],
  ['compound','C3:53*6 | G2:7*1.5 C3*1.5','6/8',64]
].map(([name,text,meter,bpm])=>({
  name,params:{k:'C',m:meter===4?'4/4':meter,n:1,s:seed,b:text,i:'viol',
    q:bpm,g:'air',r:'italian',e:1,c:'italian',t:'micro'},
  config:{text,meter,bpm,seed,key:'C',instrument:'viol',style:'air',school:'diruta',
    timing:'micro',closing:'italian',florid:1,passes:1,tries:4,silent:[]}
}));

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
    if(preset) {
      assert.equal(await page.$eval('#preset',el=>el.value),title);
      assert.equal(await page.$eval('#preset-source',el=>el.href),cases[0].source);
    }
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
  return {name,sha256:sha(bytes),seconds:pcm.length/(4*sr)};
}

async function perform(browser,mount,exercise,label) {
  const {params,name}=exercise;
  const url=mount.base+'?seed='+params.s+'#'+new URLSearchParams(params);
  console.log(name,label,'play',url);
  const fresh=await observe(browser,mount,url,false);
  assert.deepEqual(fresh.config,exercise.config);
  assert.equal(fresh.seed,seed);
  assert.deepEqual(fresh.grips[0].shape,preset?[[3,0],[2,2]]:[[4,0],[3,0]]);
  if(preset) {
    const ref=exercise.result;
    assert.equal(fresh.proposal,ref.trace.proposalSHA256);
    assert.deepEqual(fresh.bass,ref.bass);
    assert.equal(fresh.length,ref.length);
    if(!trial) {
      assert.equal(fresh.sha,ref.sha256);
      assert.deepEqual(fresh.notes,ref.notes);
    }
  }
  const seconds=fresh.length+1.6;
  console.log(name,label,'restore',fresh.notes.length,'contacts');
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
  return {pcm,report:{fresh,replay,voice}};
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


async function compare(control,run,pcm) {
  const a=control.fresh,b=run.fresh;
  for(const key of ['config','seed','proposal','bass','length']) assert.deepEqual(a[key],b[key],key);
  assert.notEqual(a.sha,b.sha);
  assert.deepEqual(a.grips[0].strokes,b.grips[0].strokes);
  const contacts=r=>r.notes.map((note,i)=>({note,file:r.files[i]}));
  const course=n=>(n[3]>>1)&7;
  const upperCourse=a.grips[0].shape[1][0];
  const changed=r=>({note:n})=>n[1]<r.bass[1] && course(n)===upperCourse;
  const keep=r=>contacts(r).filter(c=>!changed(r)(c));
  const top=r=>contacts(r).filter(changed(r));
  assert.deepEqual(keep(a),keep(b));
  assert.deepEqual(keep(control.replay),keep(run.replay));
  const upper=top(b),changes=[];
  assert.ok(upper.length>top(a).length);
  for(const {note:[key,start,end,tag],file} of top(a)) {
    const parts=upper.filter(({note:n})=>n[1]>=start && n[1]<end);
    assert.equal(parts[0].note[1],start);
    assert.equal(parts.at(-1).note[2],end);
    for(const [i,p] of parts.entries()) {
      assert.equal(p.note[0],key);
      assert.equal(p.file,file);
      assert.equal(p.note[3],i?tag|64:tag);
      if(i) {
        const lift=parts[i-1].note[2],rejoin=p.note[1];
        assert.ok(rejoin>lift);
        changes.push({lift,rejoin,gap:rejoin-lift,resumed:p.note[2]-rejoin,file});
      }
    }
  }
  assert.equal(changes.length,upper.length-top(a).length);
  assert.equal(changes.length,1);
  let existing;
  if(first) {
    assert.equal(a.grips[0].division.kind,'rejoin');
    assert.equal(top(a).length,3);
    const [before,after]=top(a).slice(-2);
    assert.ok(after.note[3]&64);
    assert.ok(changes[0].rejoin<before.note[1] && before.note[2]<after.note[1]);
    for(const route of ['fresh','replay'])
      assert.deepEqual(top(control[route]).slice(-2),top(run[route]).slice(-2));
    existing={lift:before.note[2],rejoin:after.note[1],gap:after.note[1]-before.note[2],
      file:after.file,replayRejoin:top(run.replay).at(-1).note[1]};
  }
  // Remove the added upper contact and reunite the original span. All
  // remaining fields and samples must match, including the later rejoin.
  for(const route of ['fresh','replay']) {
    const joined=contacts(run[route]);
    const at=changes[0].rejoin;
    const start=route==='fresh'?at:Math.round(at*200)/200;
    const j=joined.findIndex(({note:n})=>course(n)===upperCourse && n[1]===start);
    assert.ok(j>0);
    const [extra]=joined.splice(j,1);
    const index=joined.slice(0,j).findLastIndex(({note:n})=>course(n)===upperCourse);
    assert.ok(index>=0);
    const previous=joined[index];
    joined[index]={note:[previous.note[0],previous.note[1],extra.note[2],previous.note[3]],file:previous.file};
    assert.deepEqual(joined,contacts(control[route]));
  }
  const wavBytes=await readFile(resolve(folder,'8854',control.voice.name+'.wav'));
  assert.equal(sha(wavBytes),control.voice.sha256);
  const prior=wavBytes.subarray(44);
  const diff=difference(prior,pcm);
  assert.ok(diff.first!==null && diff.deltaDb>-65,JSON.stringify(diff));
  const padding=Buffer.alloc(.65*sr*4);
  const pair=await wav(run.voice.name+'-pair',Buffer.concat([prior,padding,pcm]));
  console.log(run.voice.name,changes,diff);
  return {changes,existing,...diff,trialStart:(prior.length+padding.length)/(4*sr),pair};
}

const mounted=await mount(port);
assert.ok(mounted.session.startsWith(pin),mounted.session);
const baseline=trial?JSON.parse(await readFile(resolve(folder,'8854/report.json'))):null;
if(trial) {
  assert.notEqual(baseline.session,mounted.session);
  assert.equal(baseline.checkpoint,mounted.checkpoint);
  assert.deepEqual(baseline.modules,mounted.modules);
}
await mkdir(out,{recursive:true});
const report={port,session:mounted.session,checkpoint:mounted.checkpoint,modules:mounted.modules,
  baseline:baseline?.session,sr,advancedTransportClock:true,runs:[]};
if(preset) Object.assign(report,{preset:title,source:cases[0].source});
const browser=await pup.launch({headless:true,pipe:true,executablePath:process.env.CHROME_PATH||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--mute-audio','--disable-background-networking','--disable-extensions',
    '--proxy-server=http://127.0.0.1:1','--proxy-bypass-list=127.0.0.1',
    '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1']});
try {
  for(const exercise of cases) {
    const {pcm,report:run}=await perform(browser,mounted,exercise,trial?'trial':'control');
    if(trial) run.comparison=await compare(baseline.runs.find(x=>x.voice.name===exercise.name),run,pcm);
    report.runs.push(run);
    console.log(run.voice);
  }
  await writeFile(resolve(out,'report.json'),JSON.stringify(report,null,2)+'\n',{flag:'wx'});
} finally {await browser.close();}
