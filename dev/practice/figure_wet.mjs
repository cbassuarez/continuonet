// node dev/practice/figure_wet.mjs --check   verifies the local archive only
// node dev/practice/figure_wet.mjs 8854      renders the pinned sampler offline
// node dev/practice/figure_wet.mjs --recheck recalculates metrics from saved windows
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {mkdir, readFile, writeFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
import {fileURLToPath} from 'node:url';
import {resolve} from 'node:path';

const root=fileURLToPath(new URL('../../',import.meta.url));
const figure=resolve(root,'local/instrument_practice/figure');
const out=resolve(figure,'wet');
const lab='http://127.0.0.1:8854/labs/continuonet/';
const session='26f33c9798686e87c2b1fd308b24953f6a7b13d27b2da5ca6f34c721f450fd92';
const checkpoint='4f134d4cd3f6c2ba8512222fc977adf8a3b8279a822d211ca3a5f7bea99529c2';
const script=sha(await readFile(fileURLToPath(import.meta.url)));
const sr=44100, levels=[0,.25,.5,.75,1], floors=[-58,-55,-52];
const mode=process.argv[2] || '--check';
assert.ok(['--check','--recheck','8854'].includes(mode));
function sha(data) {return createHash('sha256').update(data).digest('hex');}

async function archive(level) {
  const name='pedal-'+(level*100);
  const raw=await readFile(resolve(figure,'8854',name+'.json'));
  const wav=await readFile(resolve(figure,'8854',name+'.wav'));
  const r=JSON.parse(raw);
  assert.equal(r.port,8854);
  assert.equal(r.session,session);
  assert.equal(r.checkpoint,checkpoint);
  assert.equal(r.level,level);
  for(const [key,v] of Object.entries({seed:71111,instrument:'harpsichord',key:'Dm',meter:4,
    bpm:58,passes:1,style:'air',school:'diruta',closing:'italian',timing:'micro',florid:level}))
    assert.equal(r.config[key],v,key);
  assert.ok(r.config.text.startsWith('D3*4 | '.repeat(5)+'C3*2 '));
  assert.equal(r.bass.length,6);
  assert.equal(r.cut,r.bass[5]);
  assert.equal(r.cut,r.voice.openingEnd);
  assert.deepEqual(r.notes,r.bridge.notes.filter(n=>n[1]<r.cut));
  assert.deepEqual([...new Set(r.notes.map(n=>n[0]))].sort(),[50,57,62,65]);
  assert.equal(r.voice.sha256,sha(wav));
  assert.equal(wav.toString('ascii',0,4),'RIFF');
  assert.equal(wav.toString('ascii',8,16),'WAVEfmt ');
  assert.equal(wav.toString('ascii',36,40),'data');
  assert.equal(wav.readUInt16LE(20),1);
  assert.equal(wav.readUInt16LE(22),2);
  assert.equal(wav.readUInt32LE(24),sr);
  assert.equal(wav.readUInt16LE(34),16);
  assert.equal(wav.readUInt32LE(40),wav.length-44);
  const frames=Math.ceil((Math.max(r.cut,...r.notes.map(n=>n[2]))+1.6)*sr);
  assert.equal(frames*4,wav.length-44);
  return {name,wav,r,frames,archiveSHA256:sha(raw)};
}

async function pin(manifest) {
  async function get(name) {
    const response=await fetch(lab+name,{redirect:'error'});
    assert.ok(response.ok,name);
    return Buffer.from(await response.arrayBuffer());
  }
  const info=JSON.parse(await get('checkpoint.json'));
  assert.ok(info.practice);
  assert.equal(info.session,session);
  assert.equal(info.checkpoint,checkpoint);
  for(const [path,hash] of Object.entries(manifest)) assert.equal(sha(await get(path)),hash,path);
}

async function render(page,notes,frames,reference) {
  // R104's play (used in R146) routes the isolated notes directly, applying
  // a 12 ms onset and 80 ms tail taper. The archived full opening has a
  // unity bus with neither taper and one longer release horizon.
  const result=await page.evaluate(async({notes,frames,reference,sr,lab})=>{
    const {Keyboard}=await import(lab+'audio.js');
    const ctx=new OfflineAudioContext(2,frames,sr);
    const board=new Keyboard(ctx,'harpsichord');
    await board.load(new Set(notes.map(n=>n[0])),notes.some(n=>n[3]));
    if(reference) {
      for(const [m,x,y,rank] of notes) board.note(m,x,y,rank);
    } else {
      const bus=ctx.createGain();
      bus.connect(board.input);
      for(const n of notes) board.note(...n,bus);
    }
    const audio=await ctx.startRendering();
    const pcm=new Int16Array(frames*2);
    let peak=0;
    for(let ch=0;ch<2;ch++) {
      const wave=audio.getChannelData(ch);
      for(let i=0;i<frames;i++) {
        const gain=reference ? Math.min(1,i/(sr*.012),(frames-i-1)/(sr*.08)) : 1;
        const v=wave[i]*gain;
        peak=Math.max(peak,Math.abs(v));
        pcm[i*2+ch]=Math.round(32767*v);
      }
    }
    const bytes=new Uint8Array(pcm.buffer);
    let encoded='';
    for(let i=0;i<bytes.length;i+=8192) encoded+=String.fromCharCode(...bytes.subarray(i,i+8192));
    return {data:btoa(encoded),peak};
  },{notes,frames,reference,sr,lab});
  const pcm=Buffer.from(result.data,'base64');
  assert.equal(pcm.length,frames*4);
  assert.ok(result.peak>.01 && result.peak<1,result.peak);
  return {pcm,peak:result.peak};
}

function residual(wav,pcm) {
  const saved=wav.subarray(44);
  assert.equal(saved.length,pcm.length);
  let maxLsb=0,at=null,changed=0,power=0;
  for(let i=0;i<pcm.length;i+=2) {
    const d=Math.abs(pcm.readInt16LE(i)-saved.readInt16LE(i));
    if(d>maxLsb) {maxLsb=d;at=Math.floor(i/4)/sr;}
    changed+=+(d>0);
    power+=d*d;
  }
  return {original:sha(saved),rendered:sha(pcm),exact:saved.equals(pcm),maxLsb,at,changed,
    rmsDbFS:power ? 10*Math.log10(power/(pcm.length/2*32768**2)) : null};
}

function windows(parts,stop) {
  // Keep the order of operations from round146/audio.mjs. Successive 25 ms
  // steps need fractional-frame rounding on a 44.1 kHz sampling clock.
  function level(pcm,time) {
    const begin=Math.round((time-.05)*sr)*4,end=begin+4410*4;
    let power=0;
    for(let pos=begin;pos<end;pos+=2) power+=pcm.readInt16LE(pos)**2;
    return 10*Math.log10(Math.max(1e-15,power/(2*4410*32768**2)));
  }
  const rows=[];
  for(let j=0;j*.025+.05<stop-.05;j++) {
    const t=j*.025+.05;
    rows.push([t,...[2,5,9].map(pc=>level(parts[pc],t))]);
  }
  return rows;
}

function measure(rows,bass,floor) {
  const wetMs={above12:0,weakThird:0,active:0,simultaneous:0,longest:0};
  const runs={above12:[],weakThird:[],simultaneous:[]};
  function mark(key,j,margin) {
    wetMs[key]+=25;
    const seq=runs[key];
    let span=seq.at(-1);
    if(!span || span.last+1!==j) {
      span={first:j,peak:j,margin};
      seq.push(span);
    }
    span.last=j;
    if(margin>span.margin) {span.peak=j;span.margin=margin;}
  }
  for(const [j,[,d,f,a]] of rows.entries()) {
    if(a>floor && a>d+12) mark('above12',j,a-d);
    if(Math.max(d,f,a)<floor) continue;
    wetMs.active+=25;
    if(f<Math.max(d,a)-12) mark('weakThird',j,Math.max(d,a)-f);
    if(f>=Math.max(d,a)-12 && a>=Math.max(d,f)-12)
      mark('simultaneous',j,Math.min(f-Math.max(d,a),a-Math.max(d,f)));
  }
  const spans={};
  for(const [key,seq] of Object.entries(runs)) {
    const ranges=seq.map(({first,last,peak,margin})=>{
      const a=rows[first][0],b=rows[last][0];
      const bar=t=>bass.filter(x=>x<=t).length;
      return {ms:25*(1+last-first),centers:[a,b],bars:[bar(a),bar(b)],
        measuredSeconds:[Math.round((a-.05)*sr)/sr,(Math.round((b-.05)*sr)+4410)/sr],
        peak:rows[peak],margin};
    });
    assert.equal(ranges.reduce((total,r)=>total+r.ms,0),wetMs[key]);
    ranges.sort((a,b)=>b.ms-a.ms||b.margin-a.margin);
    spans[key]={runs:ranges.length,longest:ranges[0]??null,
      strongest:ranges.toSorted((a,b)=>b.margin-a.margin)[0]??null};
  }
  wetMs.longest=spans.above12.longest?.ms??0;
  return {wetMs,spans};
}

function analyze(rows,bass) {
  const byFloor=Object.fromEntries(floors.map(f=>[f,measure(rows,bass,f)]));
  return {windows:rows.length,wetMs:byFloor[-55].wetMs,byFloor};
}

const takes=await Promise.all(levels.map(archive));
const {manifest}=takes[0].r;
for(const {r} of takes) assert.deepEqual(r.manifest,manifest);
const referenceFiles={};
for(const path of ['pretrain/round104/listen.mjs','pretrain/round146/audio.mjs','dev/practice/figure_browser.mjs'])
  referenceFiles[path]=sha(await readFile(resolve(root,path)));

if(mode==='--check') {
  console.log('Authenticated five archived openings for session',session);
  console.table(takes.map(({r,name,frames})=>({name,frames,cut:r.cut,contacts:r.notes.length})));
} else if(mode==='--recheck') {
  const report=JSON.parse(await readFile(resolve(out,'report.json')));
  const raw=await readFile(resolve(out,'windows.json'));
  const traces=JSON.parse(raw);
  assert.equal(report.session,session);
  assert.equal(report.script,script);
  assert.equal(report.windowsSHA256,sha(raw));
  for(const {name,r,archiveSHA256,wav} of takes) {
    const row=report.cases[name];
    assert.equal(row.archiveSHA256,archiveSHA256);
    assert.equal(row.combined.original,sha(wav.subarray(44)));
    assert.deepEqual(row.metrics,analyze(traces[name],r.bass));
    assert.ok(row.combined.maxLsb<=1);
  }
  console.log('Recomputed five sets of wet metrics from archived windows');
} else {
  await pin(manifest);
  const site=process.env.CONTINUONET_SITE || resolve(root,'../cbassuarez.github.io');
  const pup=createRequire(resolve(site,'package.json'))('puppeteer-core');
  const browser=await pup.launch({headless:true,pipe:true,executablePath:process.env.CHROME_PATH||
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    args:['--mute-audio','--disable-background-networking','--disable-extensions',
      '--proxy-server=http://127.0.0.1:1','--proxy-bypass-list=127.0.0.1',
      '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1']});
  const traces={}, cases={};
  let version;
  try {
    version=await browser.version();
    const page=await browser.newPage();
    const blocked=[],errors=[];
    page.on('request',request=>{
      const target=new URL(request.url());
      if(target.origin!==new URL(lab).origin && !['blob:','data:'].includes(target.protocol))
        blocked.push(target.origin);
    });
    page.on('pageerror',error=>errors.push(String(error)));
    await page.goto(lab+'instrument.json');
    for(const {name,wav,r,frames,archiveSHA256} of takes) {
      const {pcm,peak}=await render(page,r.notes,frames,false);
      const combined={...residual(wav,pcm),peak,frames};
      const parts={},isolated={};
      for(const pc of [2,5,9]) {
        const notes=r.notes.filter(n=>n[0]%12===pc && n[1]<r.cut);
        const part=await render(page,notes,Math.round((r.cut+1)*sr),true);
        parts[pc]=part.pcm;
        isolated[pc]={contacts:notes.length,peak:part.peak,pcmSHA256:sha(part.pcm)};
      }
      const rows=traces[name]=windows(parts,r.cut);
      const metrics=analyze(rows,r.bass);
      cases[name]={level:r.level,bass:r.bass,cut:r.cut,archiveSHA256,wavSHA256:r.voice.sha256,
        reading:r.bridge.sha256,combined,isolated,metrics};
      console.log(name,'max LSB',combined.maxLsb,metrics.wetMs);
    }
    assert.deepEqual(blocked,[]);
    assert.deepEqual(errors,[]);
  } finally {
    await browser.close();
  }
  await pin(manifest);
  const raw=JSON.stringify(traces)+'\n';
  const report={session,checkpoint,manifest,seed:71111,script,referenceFiles,version,sr,
    stepMs:25,windowFrames:4410,floors,defaultFloor:-55,
    columns:['centerSeconds','D_dBFS','F_dBFS','A_dBFS'],windowsSHA256:sha(raw),cases};
  await mkdir(out,{recursive:true});
  await writeFile(resolve(out,'windows.json'),raw);
  await writeFile(resolve(out,'report.json'),JSON.stringify(report,null,2)+'\n');
  assert.ok(Object.values(cases).every(row=>row.combined.maxLsb<=1),'Archived PCM mismatch');
}
