// Verify the shared worker, not only a pre-rendered take. Isolate each return
// with its previous bass so the source cannot leak through a sample tail.
import {createHash} from 'node:crypto';
import {createRequire} from 'node:module';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {readFile,writeFile} from 'node:fs/promises';
import assert from 'node:assert/strict';
import {checkDecoded} from '../round030/listen/verify.mjs';

const version=process.argv[3]||'073';
assert.ok(['073','075'].includes(version));
const dir=fileURLToPath(new URL('../round'+version+'/',import.meta.url));
const root=resolve(dir,'../..'),local=resolve(root,'local/round'+version);
const site=process.env.CONTINUONET_SITE||resolve(root,'../cbassuarez.github.io');
const pup=createRequire(resolve(site,'package.json'))('puppeteer-core');
const origin='http://127.0.0.1:'+Number(process.argv[2]||8820),url=origin+'/labs/continuonet/';
const info=await (await fetch(url+'checkpoint.json')).json();
const load=async f=>JSON.parse(await readFile(f));
const report=await load(resolve(dir,'takes.json'));
report.fragments=(await load(resolve(local,'takes-'+info.source,'links.json'))).takes;
const bank=await load(resolve(local,'takes-'+info.source,'source.json'));
assert.equal(report.checkpoint,info.checkpoint);
assert.equal(bank.checkpoint,info.checkpoint);
const result={session:info.session,checkpoint:info.checkpoint,pairs:[],jobs:{},files:{},errors:[]};
const sr=44100;
const blank=s=>Buffer.alloc(4*Math.round(sr*s));
const seconds=n=>Math.round(n*1000/sr)/1000;
async function wav(name,items){
  const body=Buffer.concat(items),h=Buffer.alloc(44);
  h.write('RIFF');h.writeUInt32LE(body.length+36,4);h.write('WAVEfmt ',8);
  h.writeUInt32LE(16,16);h.writeUInt16LE(1,20);h.writeUInt16LE(2,22);
  h.writeUInt32LE(sr,24);h.writeUInt32LE(sr*4,28);h.writeUInt16LE(4,32);
  h.writeUInt16LE(16,34);h.write('data',36);h.writeUInt32LE(body.length,40);
  const file=Buffer.concat([h,body]);
  result.files[name]={duration:seconds(body.length/4),sha256:createHash('sha256').update(file).digest('hex')};
  await writeFile(resolve(local,name+'.wav'),file);
}
const browser=await pup.launch({headless:true,executablePath:process.env.CHROME_PATH||
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    args:['--mute-audio','--disable-background-networking']});
try{
  const page=await browser.newPage();
  page.on('pageerror',e=>result.errors.push(e.message));
  await page.goto(url+'instrument.json');
  await page.evaluate(async url=>{
    const worker=new Worker(url+'worker.js',{type:'module'});
    let serial=0;
    window.realize=config=>new Promise((resolve,reject)=>{
      const id=++serial,timeout=setTimeout(()=>reject(new Error('worker timed out')),180000);
      worker.onmessage=({data})=>{
        if(data.failed||data.id===id){
          clearTimeout(timeout);
          if(data.failed||data.result.error)reject(new Error(data.failed||data.result.error));
          else resolve(data.result);
        }
      };
      worker.onerror=e=>reject(new Error(e.message));
      worker.postMessage({id,kind:'realize',config});
    });
    const {open}=await import(url+'address.js'),{unpack}=await import(url+'take.js');
    window.decode=hash=>{
      const params=new URLSearchParams(hash);
      return unpack(params.get('p'),open(params));
    };
  },url);
  async function arm(id){
    const {requests,parts,take}=bank.takes[id];
    const decoded=await page.evaluate(h=>decode(h),report.fragments[id]);
    const error=checkDecoded(take,decoded);
    assert.ok(error<=.00250001);
    const entries=[];
    result.jobs[id]={codecError:error,entries};
    if(!requests)return {decoded};
    let after=null,history;
    const events=[],prior=[];
    const t={notes:[],bass:[],length:0};
    for(const [i,c] of requests.entries()){
      assert.ok(!('recall' in c.continuation)&&(!i||!c.stroke));
      const r=await page.evaluate(cfg=>realize(cfg),{...c,continuation:{...c.continuation,after}});
      const j=r.join29;
      assert.equal(j.before,after?.digest??null);
      const receipt={seed:r.seed,keep:j.keep,pause:j.pause_ms,source:r.sha256,hand:j.after.digest};
      await writeFile(resolve(local,id+'-worker-'+i+'.json'),JSON.stringify(j.after));
      assert.deepEqual(receipt,parts[i]);
      entries.push(receipt);
      history=after?.body.history30;
      if(i===2){
        const memo=after.body.pulse72;
        assert.ok(memo&&memo.bass.length===8&&memo.right.length);
        result.jobs[id].stored=JSON.stringify(memo).length;
      }
      after=j.after;
      const begin=t.length+j.pause_ms/1000,end=j.keep?r.bass[j.keep]:r.length;
      const kept=r.notes.filter(n=>!j.keep||n[1]<end-.01);
      assert.equal(kept.length,j.notes);
      for(const [m,a,b,h] of kept)t.notes.push([m,begin+a,begin+Math.min(b,end),h]);
      const bass=r.bass.slice(0,j.keep??r.bass.length);
      t.bass.push(...bass.map(x=>begin+x));
      t.length=begin+end;
      const {physical:w,starts}=after.body;
      assert.deepEqual(starts,[0]);
      const ticks=w.rows.filter(e=>!e.track).map(e=>e.tick).sort((a,b)=>a-b);
      assert.equal(bass.length,ticks.length);
      for(const row of w.rows){
        const k=parts.slice(0,i).reduce((s,row)=>s+row.keep,0)+ticks.findLastIndex(x=>x<=row.tick);
        events.push({k,...row});
      }
      prior.push({pause:j.pause_ms,tempo:w.tempo});
    }
    assert.equal(t.notes.length,take.notes.length);
    assert.equal(t.bass.length,take.bass.length);
    const order=xs=>xs.slice().sort((a,b)=>a[1]-b[1]||a[0]-b[0]||a[2]-b[2]);
    const native=order(take.notes);
    let drift=Math.max(Math.abs(t.length-take.length),...t.bass.map((x,i)=>Math.abs(x-take.bass[i])));
    order(t.notes).forEach(([m,a,b,h],i)=>{
      const [pitch,on,off,oct]=native[i];
      assert.equal(m,pitch);assert.equal(h,oct);
      drift=Math.max(drift,Math.abs(a-on),Math.abs(b-off));
    });
    assert.ok(drift<1e-8,id+' clock disagreement');
    result.jobs[id].drift=drift;
    return {decoded,history,events,prior};
  }
  async function sound({url,takes,event,instrument,sr}){
    const {Keyboard}=await import(url+'audio.js');
    const start=takes[0].bass[event-1],target=takes[0].bass[event],stop=takes[0].bass[event+1];
    const gate=Math.round((target-start)*sr),end=Math.round((stop-start)*sr),frames=end+Math.round(.65*sr);
    async function render(take){
      const ctx=new OfflineAudioContext(2,frames,sr),keys=new Keyboard(ctx,instrument);
      const notes=take.notes.filter(n=>n[1]>=start&&n[1]<stop);
      await keys.load(new Set(notes.map(n=>n[0])),notes.some(n=>n[3]));
      for(const [m,a,b,h] of notes)keys.note(m,a-start,Math.min(stop,b)-start,h);
      const raw=await ctx.startRendering();
      return [0,1].map(h=>raw.getChannelData(h));
    }
    const waves=[];
    for(const t of takes)waves.push([await render(t),await render(t),await render(t)]);
    const pcm=waves.map(()=>new Int16Array(2*frames));
    let peak=0,difference=0,prefix=0,control=0,sum=0;
    for(let ch=0;ch<2;ch++)for(let j=0;j<frames;j++){
      const [x,y]=waves.map((trials,i)=>{
        const [a,b,c]=trials.map(w=>w[ch][j]);
        const v=Math.max(Math.min(a,b),Math.min(Math.max(a,b),c));
        control=Math.max(control,Math.abs(v-a),Math.abs(v-b),Math.abs(v-c));
        peak=Math.max(peak,Math.abs(v));
        pcm[i][2*j+ch]=Math.round(32767*v*Math.min(1,j/(.025*sr),(frames-j-1)/(.11*sr)));
        return v;
      });
      if(j<gate-.02*sr)prefix=Math.max(prefix,Math.abs(x-y));
      if(j>=gate&&j<end){difference=Math.max(difference,Math.abs(x-y));sum+=(x-y)**2}
    }
    const data=pcm.map(w=>{
      const bytes=new Uint8Array(w.buffer);
      let s='';
      for(let j=0;j<bytes.length;j+=8192)s+=String.fromCharCode(...bytes.subarray(j,j+8192));
      return btoa(s);
    });
    return {data,start,stop,target,gate,peak,prefix,difference,control,rms:Math.sqrt(sum/(2*(end-gate)))};
  }
  let elapsed=0;
  const tape=[];
  for(const pair of report.memoryPairs.filter(p=>p.lag)){
    const [a,b]=[await arm(pair.ids[0]),await arm(pair.ids[1])];
    const takes=[a.decoded,b.decoded];
    const row={...pair};
    let cuePair;
    if(pair.lag){
      assert.equal(a.history.length,pair.lag);
      assert.deepEqual(a.prior,b.prior);
      if(a.prior.length===3){
        const [c,d]=pair.ids.map(id=>result.jobs[id]);
        assert.equal(c.entries.length,3);
        assert.notEqual(c.entries[0].source,d.entries[0].source);
        assert.equal(c.entries[1].source,d.entries[1].source);
        assert.notEqual(c.entries[1].hand,d.entries[1].hand);
        assert.notEqual(c.entries[2].source,d.entries[2].source);
      }
      for (const x of [a,b]){
        const chord=x.events.filter(r=>r.k===7);
        assert.ok(chord.some(r=>r.pitch===43&&r.track===0));
        assert.ok(chord.some(r=>r.pitch%12===11&&r.track===2));
      }
      const mask=xs=>xs.map((r,i)=>i===pair.cue?{...r,x:[0,...r.x.slice(1)]}:r);
      assert.deepEqual(mask(a.history),mask(b.history));
      assert.notEqual(a.history[pair.cue].x[0],b.history[pair.cue].x[0]);
      const prior=x=>x.events.filter(r=>r.k<pair.event&&(r.k!==pair.cue||r.track!==2));
      assert.deepEqual(prior(a),prior(b));
      row.identicalIntervening=prior(a).filter(r=>r.k>pair.cue).length;
      const pitches=x=>x.events.filter(r=>r.k===pair.event&&r.track===2).map(r=>r.pitch);
      row.pitches=[pitches(a),pitches(b)];
      assert.notDeepEqual(...row.pitches);
      assert.ok(row.pitches[1].length>row.pitches[0].length);
      const score=x=>x.events.filter(r=>r.track!==2);
      assert.deepEqual(score(a),score(b));
      const evidence=pair.ids.map(id=>report.cases[id].evidence);
      assert.deepEqual(evidence[0].input.slice(0,20),evidence[1].input.slice(0,20));
      assert.deepEqual(evidence.map(v=>v.activity[1]),[0,1]);
      const {data,...cue}=await page.evaluate(sound,{url,takes,event:pair.cue,instrument:pair.instrument,sr});
      assert.ok(cue.difference>.001&&cue.difference>100*cue.control);
      row.cueSound=cue;
      const source=data.map(t=>Buffer.from(t,'base64'));
      cuePair=[source[0],blank(.38),source[1],blank(.8)];
      row.cues=[elapsed+cue.gate,elapsed+cue.gate+(source[0].length+cuePair[1].length)/4].map(seconds);
      tape.push(...cuePair);
      elapsed=tape.reduce((s,b)=>s+b.length/4,0);
    }
    assert.deepEqual(a.decoded.bass,b.decoded.bass);
    const {data,...clip}=await page.evaluate(sound,{url,takes,event:pair.event,instrument:pair.instrument,sr});
    assert.ok(clip.peak>.01&&clip.peak<1&&clip.prefix<.00001&&clip.difference>.001&&
        clip.difference>100*clip.control,JSON.stringify(clip));
    const [first,second]=data.map(t=>Buffer.from(t,'base64')),gap=blank(.38);
    const clips=[first,gap,second];
    row.sound=clip;
    row.changes=[elapsed+clip.gate,elapsed+clip.gate+(first.length+gap.length)/4].map(seconds);
    await wav('continuonet-r'+version+'-'+pair.name,clips);
    await wav('continuonet-r'+version+'-'+pair.name+'-context',[...cuePair,...clips]);
    tape.push(...clips,blank(.7));
    elapsed=tape.reduce((s,b)=>s+b.length/4,0);
    console.log(pair.name,row.changes,clip.difference);
    result.pairs.push(row);
  }
  for(const p of report.memoryPairs.filter(p=>!p.lag)){
    const id=p.ids[0];
    const {decoded}=await arm(id);
    const fresh=await page.evaluate(cfg=>realize(cfg),bank.takes[id].config);
    assert.equal(fresh.sha256,report.cases[id].sha256);
    assert.equal(fresh.seed,report.cases[id].seed);
    assert.equal(fresh.notes.length,decoded.notes.length);
    result.jobs[id].raw=fresh.sha256;
  }
  assert.deepEqual(result.errors,[]);
  await wav('continuonet-r'+version+'-returns',tape.slice(0,-1));
  await writeFile(resolve(dir,'sound.json'),JSON.stringify(result,null,1)+'\n');
}finally{await browser.close()}
