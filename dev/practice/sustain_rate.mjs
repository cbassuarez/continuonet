// node dev/practice/sustain_rate.mjs [PORT [PIN]]
// Replay the three identical saved Play schedules on the mounted sampler,
// routing the instrument bus directly to a mono 48 kHz OfflineAudioContext.
// Inspect decoded PCM, source starts and curves separately from the room.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {fileURLToPath} from 'node:url';
import {readFile,mkdir,writeFile} from 'node:fs/promises';
import {resolve} from 'node:path';
const root=fileURLToPath(new URL('../../',import.meta.url));
const site=process.env.CONTINUONET_SITE||resolve(root,'../cbassuarez.github.io');
const puppeteer=createRequire(resolve(site,'package.json'))('puppeteer-core');
const port=Number(process.argv[2]||60140);
const pin=process.argv[3]||(port===60140?'e40d7da9b189c4585b3b2880478467e7d2599268a050acaf197507e9e0b73776':'');
assert.match(pin,/^[a-f0-9]{64}$/);
assert.ok(Number.isInteger(port) && port>8859 && port<65536);
const base='http://127.0.0.1:'+port+'/labs/continuonet/';
const folder=resolve(root,'local/instrument_practice/sustain');
const receipts=async id=>JSON.parse(await readFile(resolve(folder,'listen',String(id),'report.json'),'utf8'));
const control=await receipts(8855),trial=await receipts(port);
assert.equal(control.session,'bd7d67e0fbf3eab281d61f8a87f643f431371cec6f7a8cbd9160181ae065b25f');
assert.equal(trial.session,pin);
const requests=control.runs.map((r,i)=>{
  const current=trial.runs[i];
  assert.equal(r.fresh.sha,current.fresh.sha);
  assert.deepEqual(r.fresh.notes,current.fresh.notes);
  return {name:r.request.name,notes:r.fresh.notes,duration:r.voice.seconds,prior:r.voice.strokes,
    originalRate:current.voice.strokes};
});
const fs=48000;
async function check({requests,fs,pin,index,strings}) {
  const ensure=(ok,msg)=>{if(!ok) throw Error(msg);};
  const near=(x,y)=>Math.abs(x-y)<1e-8;
  const checkpoint=await (await fetch('./checkpoint.json')).json();
  ensure(checkpoint.session===pin && checkpoint.sustain===index,'wrong mount');
  if(checkpoint.sustainRepair) ensure(checkpoint.sustainRepair===strings,'wrong sampler repair');
  // Direct convolution over both signs of the tap index. The reference
  // operates on the unextended recording, never on a shifted output slice.
  const targetSHA='d824528edd21943fae364005d31485270673d53b6634cc34bf929b767f887bea';
  function correction(src) {
    const half=Math.round(fs*.0015),center=Math.round(fs*3.239),radius=Math.round(fs*.022);
    const taps=Array.from({length:2*half+1},(_,i)=>{
      const k=i-half;
      if(!k) return 1;
      const a=2*Math.PI*4000*k/fs;
      return Math.sin(a)/a*Math.cos(Math.PI*k/(2*half))**2;
    });
    const dc=taps.reduce((s,t)=>s+t,0);
    const patch=Float32Array.from({length:2*radius+1},(_,i)=>{
      const j=center+i-radius;
      const low=taps.reduce((s,t,k)=>s+t*src[j+k-half],0)/dc;
      const amount=.74*Math.sin(Math.PI*i/(2*radius))**2;
      return src[j]*(1-amount)+low*amount;
    });
    return {first:center-radius,patch,center,radius,taps:taps.length};
  }
  const {Keyboard}=await import('./audio.js');
  const {sustainInfo}=await import('./strings.js');
  const calls=[],stopped=new WeakMap(),gains=new WeakMap(),curves=new WeakMap();
  function tap(proto,key,cb) {
    const original=proto[key];
    proto[key]=function(...args) {
      cb(this,...args);
      return original.apply(this,args);
    };
  }
  tap(AudioNode.prototype,'connect',(src,node)=>{
    if(src instanceof AudioBufferSourceNode) gains.set(src,node.gain);
  });
  tap(AudioBufferSourceNode.prototype,'start',(node,at,offset)=>calls.push({node,at,offset}));
  tap(AudioBufferSourceNode.prototype,'stop',(node,at)=>stopped.set(node,at));
  tap(AudioParam.prototype,'setValueCurveAtTime',(param,values,at,width)=>{
    ensure(values.length>1 && values.every(x=>Number.isFinite(x)&&x>=0),'invalid fade');
    curves.set(param,{values:Array.from(values),at,width});
  });
  // Compare the exact one-sample step and the largest nearby step against
  // the previous and following 20 ms, excluding the central 1 ms. Curvature
  // picks up a join transient even where the surrounding bow is very quiet.
  function boundary(x,j) {
    const first=i=>Math.abs(x[i]-x[i-1]);
    const second=i=>Math.abs(x[i]-2*x[i-1]+x[i-2]);
    const out={frame:j,step:first(j)};
    for(const [name,f] of [['slope',first],['curvature',second]]) {
      let local=0,nearby=0;
      for(let k=-960;k<=960;k++) {
        if(Math.abs(k)<24) local=Math.max(local,f(j+k));
        else nearby=Math.max(nearby,f(j+k));
      }
      ensure(Number.isFinite(local+nearby) && nearby>0,'boundary outside buffer');
      out[name]={local,nearby,ratio:local/nearby};
    }
    return out;
  }

  const runs=[];
  for(const {name,notes,duration,prior,originalRate} of requests) {
    const c=new OfflineAudioContext(1,Math.round(fs*duration),fs);
    const board=new Keyboard(c,'viol');
    await board.load(new Set(notes.map(n=>n[0])));
    const bus=c.createGain();
    bus.connect(c.destination);
    const {map,sound,cache}=board.strings.sustain;
    const frame=n=>Math.round(n*fs/map.fs);
    const count=frame(map.patch);
    const rows=Object.values(board.strings.notes).flat();
    const side=sound.getChannelData(0);
    ensure(sound.sampleRate===fs && count===7680 && side.every(Number.isFinite),'invalid sidecar');
    const sideError=side.length-count*Object.keys(map.files).length;
    ensure(Math.abs(sideError)<=1,'sidecar duration');
    const seen=new Map(),strokes=[];
    for(const [i,n] of notes.entries()) {
      calls.length=0;
      const file=board.note(...n,bus);
      const tag=name+' #'+i+' '+file;
      const [,on,off]=n;
      const row=rows.find(s=>s.file===file),old=prior[i],prev=originalRate[i];
      ensure(calls.length===2 && row && file===old.file,tag+' starts');
      const [body,tail]=calls,buffer=body.node.buffer,info=sustainInfo(buffer);
      const original=board.strings.ready.get(file);
      ensure(buffer.sampleRate===fs && buffer===tail.node.buffer,tag+' release buffer');
      const rate=body.node.playbackRate.value;
      ensure(rate===old.body.rate && rate===tail.node.playbackRate.value,tag+' playback rate');
      ensure(near(body.at,on) && near(body.offset,old.body.offset) && near(tail.at,old.release.at),tag+' offset');
      ensure(!body.node.loop && !tail.node.loop && near(stopped.get(body.node),off),tag+' stop');
      ensure(Boolean(info)===old.body.loop && Boolean(info)===Boolean(prev.body.restored),tag+' routing');
      ensure(Math.abs(original.duration-old.body.frames/old.body.sampleRate)<2/fs,tag+' decoded duration');
      const left=curves.get(gains.get(body.node)),right=curves.get(gains.get(tail.node));
      for(const curve of [left,right]) ensure(near(curve.at,tail.at) && near(curve.at+curve.width,off) &&
        curve.values.length===33,tag+' release clock');
      ensure(left.values.at(-1)===0 && right.values[0]===0 && left.values[0]>0 && right.values.at(-1)>0,
        tag+' release endpoints');
      const slope=v=>Math.max(...v.slice(1).map((x,k)=>Math.abs(x-v[k])))/Math.max(...v);
      const maxGainStep=Math.max(slope(left.values),slope(right.values));
      const output=buffer.getChannelData(0);
      ensure(output.every(Number.isFinite) && near(buffer.duration,buffer.length/fs),tag+' output PCM');
      const bodyMargin=buffer.duration-body.offset-(off-on)*rate;
      const releaseMargin=buffer.duration-tail.offset-(off-tail.at)*rate;
      ensure(bodyMargin>0 && releaseMargin>0,tag+' truncated source');
      const item={i,file,off,on,offset:body.offset,rate,duration:buffer.duration,
        info,bodyMargin,releaseMargin,tail:tail.offset,fade:tail.at,maxGainStep,
        tailDeltaMs:1000*(tail.offset-(info?.extension??0)-old.release.offset)};
      if(!info) ensure(buffer===original,tag+' bypass');
      else {
        const meta=map.files[file];
        const src=original.getChannelData(0);
        const start=frame(meta.patch),index=count*meta.index,extra=Math.round(info.extension*fs);
        ensure(meta.sample===row.sha256 && start%480===0 && index+count<=side.length,tag+' patch index');
        ensure(buffer.length===src.length+extra && info.file===file,tag+' restored duration');
        ensure(Math.abs(prev.body.restored.extension-info.extension)<2/fs,tag+' extension selection');
        const splice=extra?meta.options.find(o=>frame(o.end)-frame(o.start)===extra &&
          frame(o.end)-frame(map.width)===Math.round(fs*info.seam)):null;
        const end=extra?frame(splice.end):Infinity,w=frame(map.width);
        const key=file+'/'+(extra?splice.end+'-'+splice.start:'raw');
        ensure(cache.get(key)===buffer,tag+' cache key');
        item.reused=seen.has(key);
        if(item.reused) ensure(seen.get(key)===buffer,tag+' cache identity');
        seen.set(key,buffer);
        // The first trial copied both matching margins directly. Later
        // trials blend them over 12 ms before the optional longer splice.
        const margin=pin==='e40d7da9b189c4585b3b2880478467e7d2599268a050acaf197507e9e0b73776'
          ? 0 : Math.round(.012*fs);
        const repair=checkpoint.sustainRepair && meta.sample===targetSHA ? correction(src) : null;
        const raw=j=>{
          if(repair && j>=repair.first && j<repair.first+repair.patch.length)
            return repair.patch[j-repair.first];
          const k=j-start,d=Math.min(k,count-1-k);
          if(d<0) return src[j];
          if(d>=margin) return side[index+k];
          const t=Math.sin(Math.PI*d/(2*(margin-1)))**2;
          return Math.fround(src[j]*(1-t)+side[index+k]*t);
        };
        item.marginFrames=margin;
        // Verify every untouched, inserted and shifted frame with independent
        // read indices. Verify both ends and all samples of the cosine blend.
        let error=0;
        for(let j=0;j<output.length;j++) {
          let expected;
          if(j<end-w) expected=raw(j);
          else if(j>=end) expected=raw(j-extra);
          else {
            const f=Math.sin(Math.PI*(j-end+w)/(2*(w-1)))**2;
            expected=((1-f)*raw(j)+f*raw(j-extra))/Math.sqrt(1-2*(1-splice.correlation)*f*(1-f));
          }
          error=Math.max(error,Math.abs(output[j]-expected));
        }
        ensure(error<=1e-7,tag+' inserted PCM');
        if(repair) {
          const {first,center,radius,taps,patch}=repair;
          ensure((!extra || first>=end-extra) && first>=start+count,tag+' repair outside original source');
          let changed=0,maxDelta=0,localError=0;
          for(let k=0;k<patch.length;k++) {
            const j=first+k,y=output[j+extra],delta=Math.abs(y-src[j]);
            if(delta) changed++;
            maxDelta=Math.max(maxDelta,delta);
            localError=Math.max(localError,Math.abs(y-patch[k]));
          }
          ensure(changed>0 && changed<2*radius && maxDelta>1e-5 && localError<1e-7,tag+' FIR');
          const at=on+((center+extra)/fs-body.offset)/rate;
          ensure(at>on && at<tail.at,tag+' repair timing');
          item.repair={center,radius,taps,changed,maxDelta,localError,at};
        }
        const edges=[];
        for(const j of [start,start+count]) {
          if(j<end-w) edges.push(j);
          if(j+extra>=end) edges.push(j+extra);
        }
        item.sourceError=error;
        item.patchEdges=edges.map(j=>boundary(output,j));
        item.blendEdges=extra?[end-w,end].map(j=>boundary(output,j)):[];
      }
      strokes.push(item);
    }

    const audio=await c.startRendering(),pcm=audio.getChannelData(0);
    let power=0,peak=0;
    for(const x of pcm) {
      peak=Math.max(peak,Math.abs(x));
      power+=x*x;
    }
    ensure(Number.isFinite(peak+power) && peak>.001,'invalid dry render');
    for(const s of strokes) {
      s.rendered=[s.fade,s.off].map(t=>boundary(pcm,Math.round(fs*t)));
      if(!s.info) continue;
      s.renderedEdges=[...s.patchEdges,...s.blendEdges].map(e=>s.on+(e.frame/fs-s.offset)/s.rate)
        .filter(t=>t>s.on && t<s.off).map(t=>boundary(pcm,Math.round(fs*t)));
    }
    runs.push({name,peak,rms:Math.sqrt(power/pcm.length),sideError,strokes});
  }
  return runs;
}
const browser=await puppeteer.launch({headless:true,pipe:true,executablePath:process.env.CHROME_PATH||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--mute-audio','--disable-background-networking','--disable-extensions',
    '--proxy-server=http://127.0.0.1:1','--proxy-bypass-list=127.0.0.1',
    '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1']});
let runs;
try {
  const page=await browser.newPage();
  await page.goto(base+'checkpoint.json');
  runs=await page.evaluate(check,{requests,fs,pin,index:trial.index,strings:trial.modules['strings.js']});
} finally {await browser.close();}
const directory=resolve(folder,'rates');
await mkdir(directory,{recursive:true});
const strokes=runs.flatMap(r=>r.strokes);
const summary={contacts:strokes.length,restored:strokes.filter(s=>s.info).length,
  repairs:strokes.filter(s=>s.repair).length,
  reuse:strokes.filter(s=>s.reused).length,subsecondBypasses:strokes.filter(s=>!s.info&&s.off-s.on<1).length,
  maxGainStep:Math.max(...strokes.map(s=>s.maxGainStep)),maxPCMError:Math.max(...strokes.map(s=>s.sourceError??0))};
for(const group of ['patchEdges','blendEdges','renderedEdges','rendered']) {
  const edges=strokes.flatMap(s=>s[group]??[]);
  summary[group]={count:edges.length,slope:Math.max(...edges.map(e=>e.slope.ratio)),
    curvature:Math.max(...edges.map(e=>e.curvature.ratio))};
}
console.log(summary);
await writeFile(resolve(directory,port+'.json'),JSON.stringify({fs,pin,control:control.session,summary,runs},null,2)+'\n',{flag:'wx'});
