// Compare the dry sample handoff. No server, synthesis or browser required.
import {readFileSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {resolve} from 'node:path';
import assert from 'node:assert/strict';

const root = fileURLToPath(new URL('../../', import.meta.url));
const local = resolve(root, 'local/instrument_practice');
const src = readFileSync(resolve(root,'dev/practice/strings.js'),'utf8');
const release = readFileSync(resolve(root,'dev/practice/release.js'),'utf8');
const edits = [
  [src.slice(src.indexOf('function releaseAt'),src.indexOf('export class Strings')),release+'\n'],
  ['const [tail, correlation] = releaseAt(', 'const [tail, correlation, scale] = releaseAt('],
  ['right[j] = gain*f;', 'right[j] = gain*f*scale;'],
];
let alternate=src;
for(const [a,b] of edits){
  assert.ok(a.length>0);
  assert.equal(alternate.split(a).length,2,a);
  alternate=alternate.replace(a,b);
}
if(process.argv.includes('--candidate') || process.argv.includes('--control')){
  process.stdout.write(process.argv.includes('--candidate')?alternate:src);
} else {
const load=s=>import('data:text/javascript;base64,'+Buffer.from(s).toString('base64'));
const old=await load(src), trial=await load(alternate);
const digest=bytes=>createHash('sha256').update(bytes).digest('hex');

const fs=44100;
const samples=new Map(), bank={};
for (const folder of ['viol','tasto']){
  const dir=resolve(local,'banks',folder);
  const notes=JSON.parse(readFileSync(resolve(dir,'manifest.json'))).notes;
  for (const [key,rows] of Object.entries(notes)){
    const group=bank[key]??=[];
    for (const row of rows){
      if(folder==='tasto' && !row.course) continue;
      if(folder==='tasto') row.technique='tasto';
      group.push(row);
      if(samples.has(row.file))continue;
      const path=resolve(dir,row.file);
      assert.equal(digest(readFileSync(path)),row.sha256);
      const pcm=execFileSync('flac',['-s','-d','-c','--force-raw-format','--endian=little','--sign=signed',path]);
      const x=Float32Array.from(new Int16Array(pcm.buffer,pcm.byteOffset,pcm.byteLength/2),n=>n/32768);
      samples.set(row.file,{sampleRate:fs, getChannelData:()=>x});
    }
  }
}
assert.equal(samples.size,144);

// Capture the real Strings.note source offsets, loops and Web Audio curves.
// Interpolate the two dry mono voices only, before contact muting and the room.
function sources(lib,m,d,tag,notes){
  const voices=[];
  const ctx={
    createGain(){
      const gain={
        setValueAtTime(value,time){this.start=time;},
        linearRampToValueAtTime(value,time){this.ramp=time;this.level=value;},
        setValueCurveAtTime(values,t,w){this.values=values;this.t=t;this.w=w;},
        setTargetAtTime(value,t,tau){this.damp=t;this.tau=tau;}
      };
      return {connect(){},gain};
    },
    createBufferSource(){
      const node={playbackRate:{},connect(dst){this.gain=dst.gain;return dst;},
        start(time,offset){this.time=time;this.offset=offset;voices.push(this);},stop(time){this.stopAt=time;}};
      return node;
    }
  };
  const player=Object.assign(Object.create(lib.Strings.prototype),
    {c:ctx,kind:'viol',ready:samples,ringing:new WeakMap(),notes});
  const name=player.note(m,0,d,ctx,tag);
  assert.equal(voices.length,2);
  return {name,voices};
}

function frame(v,t){
  if(t<v.time || t>=v.stopAt)return 0;
  const x=v.buffer.getChannelData(0),g=v.gain;
  let a=(v.offset+(t-v.time)*v.playbackRate.value)*fs;
  if(v.loop&&a>=v.loopEnd*fs){
    const begin=v.loopStart*fs;
    a=begin+(a-begin)%((v.loopEnd-v.loopStart)*fs);
  }
  const i=Math.floor(a),f=a-i;
  if(i>=x.length)return 0;
  const j=v.loop&&i+1>=Math.round(v.loopEnd*fs)?Math.round(v.loopStart*fs):i+1;
  const y=(1-f)*x[i]+f*(x[j]||0);
  if(t<g.t)return y*g.level*Math.min(1,(t-g.start)/(g.ramp-g.start));
  if(t<g.t+g.w){
    const a=(t-g.t)/g.w*(g.values.length-1),b=Math.floor(a);
    return y*((1-(a-b))*g.values[b]+(a-b)*(g.values[b+1]??g.values[b]));
  }
  return y*g.values.at(-1)*(t>g.damp?Math.exp(-(t-g.damp)/g.tau):1);
}

function compare(piece,m,start,d,tag,notes=bank) {
  const a=sources(old,m,d,tag,notes),b=sources(trial,m,d,tag,notes);
  assert.equal(a.name,b.name);
  for (let i=0;i<2;i++)for(const prop of ['buffer','time','offset','loopStart','loopEnd','stopAt'])
    assert.equal(a.voices[i][prop],b.voices[i][prop]);
  const [v,u]=a.voices;
  const [L,R]=b.voices;
  const width=u.gain.w,begin=u.time;
  const scale=R.gain.values.at(-1)/u.gain.values.at(-1);
  assert.ok(scale>=.24999&&scale<=1);
  let left=0,right=0,body=0,pre=0,ex=0,post=0,resid=0,wet=0,peak=0,moment=0;
  const natural={...v,gain:{...v.gain,t:Infinity}};
  const n=Math.floor(width*fs);
  for(let i=0;i<n;i++){
    const t=i/fs;
    const prior=frame(v,begin-width+t);
    assert.equal(prior,frame(L,begin-width+t));
    left+=prior**2;
    const y=frame(v,begin+t)+frame(u,begin+t);
    const z=frame(L,begin+t)+frame(R,begin+t);
    if(i>=n/2){
      right+=y*y;post+=z*z;
      body+=frame(natural,begin+t)**2;
      moment++;
    }
    pre+=frame(u,d+t)**2;
    ex+=frame(R,d+t)**2;
    resid+=(y-z)**2;
    wet+=y*y;
    peak=Math.max(peak,Math.abs(z));
  }
  assert.ok(left>0&&right>0&&wet>0&&peak<1);
  const db=v=>10*Math.log10(v);
  // Compare the last half of the fade with an entire fade width of live
  // bow immediately before it, using mean squares for both.
  const ratio=n/moment;
  return {piece,m,tag,start,d,source:a.name,trimDb:db(scale*scale),oldDb:db(ratio*right/left),
    newDb:db(ratio*post/left),bodyDb:db(ratio*body/left),releaseDb:db(pre/left),
    candidateDb:db(ex/left),changeDb:db(resid/wet),peak};
}

const schedule=readFileSync(resolve(local,'course-fidelity-71102.json'));
const plays=JSON.parse(schedule).map(([piece,m,a,b,tag])=>compare(piece,m,a,b-a,tag));
const choices=[],separate=[];
const byRoot=[62,57,52,48,43,38];
const layers=['p','mf','f'];
const exercised=new Set();
for(const [s,rows] of Object.entries(bank)){
  const m=+s;
  const tests=[.125,.245,.5,1,4,9];
  for(const row of rows) {
    if(exercised.has(row.file))continue;
    exercised.add(row.file);
    const course=row.course??(byRoot.findIndex(t=>m>=t)+1);
    const tag=2*course+16*layers.indexOf(row.layer)+(byRoot[course-1]===m?128:0)+(row.technique?256:0);
    for(const d of tests)separate.push(compare('isolated',m,0,d,tag,{[m]:[row]}));
  }
  byRoot.forEach((n,i)=>{
    if(m<n||m>n+7)return;
    for(let j=0;j<3;j++)for(let t of [0,256]){
      if(t&&!rows.some(r=>r.course===i+1&&r.layer===layers[j]&&r.technique))continue;
      const tag=2*(i+1)+16*j+(m===n?128:0)+t;
      for(const d of tests)choices.push(compare('mapped',m,0,d,tag));
    }
  });
}
console.log(JSON.stringify({schedule:digest(schedule),source:digest(src),
  candidate:digest(alternate),plays,choices,separate}));
}
