// node dev/practice/bow_length.mjs
// node dev/practice/bow_length.mjs --slur
// For a rebuild with changed Git metadata, append --pins CONTROL_SESSION TRIAL_SESSION.
// Compare the same exercises in two R120 practice mounts. Observe the whole
// performance twice, first from the reader and then from the local take URL.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {mkdir,readFile,writeFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';

const root=fileURLToPath(new URL('../../',import.meta.url));
const site=process.env.CONTINUONET_SITE||resolve(root,'../cbassuarez.github.io');
const pup=createRequire(resolve(site,'package.json'))('puppeteer-core');
const slur=process.argv[2]==='--slur';
const args=process.argv.slice(slur?3:2);
const lengthPin='51faa8dc553e448ff78a4ab71511b18ca60c0f664582808fbf25921138d5ad52';
const slurPin='7890f9f6f70222a0fd868c4cdc9a6a7e6693882e63b35f57de20a27e2d790bb4';
if(args.length) assert.ok(args.length===3 && args[0]==='--pins' &&
  args.slice(1).every(pin=>/^[a-f0-9]{12,64}$/.test(pin)),'Expected [--slur] [--pins CONTROL TRIAL]');
const out=resolve(root,'local/instrument_practice',slur?'bow_slur':'bow_length');
const sha=x=>createHash('sha256').update(x).digest('hex');
const sr=44100;
const cases=[];
for(const [name,s] of [['whole',96131],['compound',96136]]) {
  const ref=await readFile(resolve(out,'../window_'+name+'.json'));
  const [config,trial]=JSON.parse(ref).find(([c])=>c.seed===s);
  const params={k:'C',m:name==='whole'?'4/4':'6/8',n:1,s,b:config.text,i:'viol',
    q:config.bpm,g:'air',r:'italian',e:1,c:'italian',t:'micro'};
  cases.push({name,params,config,trial:trial.sha256,proposal:trial.trace.proposalSHA256,
    seconds:trial.length+1.6});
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
    await page.waitForFunction(()=>calls.length===reading.notes.length,{timeout:30000+r.length*1000});
    const calls=await page.evaluate(()=>window.calls);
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
async function render(browser,mount,fresh,seconds,dry=false) {
  const page=await browser.newPage();
  try {
    await page.goto(mount.base+'checkpoint.json');
    const audio=await page.evaluate(async({notes,sr,seconds,fade,dry})=>{
      const {Keyboard}=await import('./audio.js');
      const c=new OfflineAudioContext(2,Math.round(sr*seconds),sr);
      const board=new Keyboard(c,'viol');
      await board.load(new Set(notes.map(n=>n[0])));
      const bus=c.createGain();
      bus.connect(dry?c.destination:board.input);
      const files=notes.map(n=>board.note(...n,bus));
      const b=await c.startRendering(), pcm=new Int16Array(2*b.length);
      const channels=[b.getChannelData(0),b.getChannelData(1)];
      let peak=0,power=0,side=0;
      for(let i=0;i<b.length;i++) {
        const gain=fade?Math.min(1,(b.length-i-1)/(.08*sr)):1;
        for(let ch=0;ch<2;ch++) {
          const x=channels[ch][i]*gain;
          peak=Math.max(peak,Math.abs(x));
          power+=x*x;
          pcm[2*i+ch]=Math.round(x*32767);
        }
        side+=((channels[0][i]-channels[1][i])*gain)**2;
      }
      const bytes=new Uint8Array(pcm.buffer);
      let binary='';
      for(let i=0;i<bytes.length;i+=16384) binary+=String.fromCharCode(...bytes.subarray(i,i+16384));
      return {peak,rmsDb:10*Math.log10(power/pcm.length),sideDb:10*Math.log10(side/power),
        files,encoded:btoa(binary)};
    },{notes:fresh.notes,sr,seconds,fade:seconds<fresh.length+1.6,dry});
    const {files,encoded,...stats}=audio;
    assert.deepEqual(files,fresh.files);
    assert.ok(stats.peak<1 && stats.peak>.001 && Number.isFinite(stats.rmsDb));
    if(!dry) assert.ok(Number.isFinite(stats.sideDb));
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
  await writeFile(resolve(out,name+'.wav'),bytes);
  return {name,sha256:sha(bytes),seconds:pcm.length/(4*sr)};
}

async function perform(browser,mount,exercise,label) {
  const {params,name,seconds}=exercise;
  const url=mount.base+'?seed='+params.s+'#'+new URLSearchParams(params);
  console.log(name,label,'play',url);
  const fresh=await observe(browser,mount,url,false);
  assert.deepEqual(fresh.config,exercise.config);
  assert.equal(fresh.proposal,exercise.proposal);
  if(slur || label==='trial') assert.equal(fresh.sha,exercise.trial);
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
  const voice={...await wav(name+'-'+label,pcm),...stats};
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

async function compare(browser,control,trial,exercise) {
  const a=await perform(browser,control,exercise,'control');
  const b=await perform(browser,trial,exercise,'trial');
  const one=a.report.fresh,two=b.report.fresh;
  assert.deepEqual(one.config,two.config);
  assert.equal(one.seed,two.seed);
  assert.equal(one.proposal,two.proposal);
  assert.deepEqual(one.bass,two.bass);
  assert.equal(one.length,two.length);
  if(slur) {
    // Background worker preparation may finish at different times. Compare
    // the full played and restored readings and the actual packed addresses.
    const identity=({requests,url,link,...reading})=>({...reading,
      url:new URL(url).hash,link:link && new URL(link).hash});
    assert.deepEqual(identity(one),identity(two));
    assert.deepEqual(identity(a.report.replay),identity(b.report.replay));
  } else assert.notEqual(one.sha,two.sha);
  const diff=difference(a.pcm,b.pcm);
  if(slur && exercise.name==='compound') {
    // Offline Web Audio can differ by one PCM step even between two control
    // renders. Measure that floor with and without the room.
    const repeat=await render(browser,control,one,exercise.seconds);
    diff.repeat=difference(a.pcm,repeat.pcm);
    const dryA=await render(browser,control,one,exercise.seconds,true);
    const dryB=await render(browser,trial,two,exercise.seconds,true);
    const dryRepeat=await render(browser,control,one,exercise.seconds,true);
    diff.dry=difference(dryA.pcm,dryB.pcm);
    diff.dryRepeat=difference(dryA.pcm,dryRepeat.pcm);
    for(const residual of [diff,diff.repeat,diff.dry,diff.dryRepeat]) {
      assert.ok(residual.maxLsb<=1 && (residual.deltaDb===null || residual.deltaDb < -115),
        JSON.stringify(residual));
    }
  } else {
    assert.ok(diff.first!==null && Number.isFinite(diff.deltaDb),'No change in the wet stereo output');
    if(!slur) assert.ok(diff.deltaDb>-50,'Little changed in the wet stereo output: '+diff.deltaDb);
  }
  const gap=Buffer.alloc(.65*sr*4);
  const pair=await wav(exercise.name+'-pair',Buffer.concat([a.pcm,gap,b.pcm]));
  const metrics={...diff,trialStart:(a.pcm.length+gap.length)/(4*sr),pair};
  console.log(exercise.name,metrics);
  return {exercise,control:a.report,trial:b.report,...metrics};
}

assert.equal(cases.length,2);
const control=await mount(slur?8859:8858),trial=await mount(slur?8857:8859);
const controls=args.length?[args[1]]:slur?[lengthPin]:['be26c5cd5bc9','2a408c786e13'];
assert.ok(controls.some(pin=>control.session.startsWith(pin)),control.session);
assert.ok(trial.session.startsWith(args[2] || (slur?slurPin:lengthPin)),trial.session);
assert.notEqual(control.session,trial.session);
if(slur) {
  assert.notEqual(control.modules['strings.js'],trial.modules['strings.js']);
  assert.deepEqual({...control.modules,'strings.js':trial.modules['strings.js']},trial.modules);
} else {
  assert.deepEqual(control.modules,trial.modules);
}
await mkdir(out,{recursive:true});
const report={control:control.session,trial:trial.session,checkpoint:trial.checkpoint,modules:trial.modules,sr,runs:[]};
if(slur) report.controlModules=control.modules;
const browser=await pup.launch({headless:true,pipe:true,executablePath:process.env.CHROME_PATH||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--mute-audio','--disable-background-networking','--disable-extensions',
    '--proxy-server=http://127.0.0.1:1','--proxy-bypass-list=127.0.0.1',
    '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1']});
try {
  report.runs=await Promise.all(cases.map(exercise=>compare(browser,control,trial,exercise)));
  await writeFile(resolve(out,'report.json'),JSON.stringify(report,null,2)+'\n');
} finally {await browser.close();}
