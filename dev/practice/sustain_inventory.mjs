// Trace the exact sampler module pinned by sustain_inventory.py. No browser,
// output device or HTTP. FLACs are decoded to memory for the slur and release
// calculations. Recording nodes collect source times without rendering audio.
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {readFileSync,writeFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';

const root=fileURLToPath(new URL('../../',import.meta.url));
const local=resolve(root,'local/instrument_practice');
const seed=Number(process.argv[2]??71102);
assert.ok([71102,71107].includes(seed));
const out=resolve(local,'sustain/inventory',seed===71102?'':'seed-'+seed);
const sha=x=>createHash('sha256').update(x).digest('hex');
const read=n=>readFileSync(resolve(out,n));
const write=(n,value,indent)=>writeFileSync(resolve(out,n),JSON.stringify(value,null,indent)+'\n');
const native=JSON.parse(read('native.json')), manifest=JSON.parse(read('manifest.json'));
assert.equal(native.reference??native.session,'bd7d67e0fbf3eab281d61f8a87f643f431371cec6f7a8cbd9160181ae065b25f');
if(native.reference) assert.equal(native.resources,'7270c21e9df03b9df9e23f2268adcc808bb464ef663f0d8af2fe779e67839baf');
assert.equal(native.manifest['strings.js'],sha(read('strings.mjs')));
assert.equal(native.bank,sha(read('manifest.json')));
assert.equal(native.cases.length,39);
assert.ok(native.cases.every(item=>item.spec.seed===seed));
const {Strings,sample,sounding}=await import(pathToFileURL(resolve(out,'strings.mjs')));
const layers=['p','mf','f'],tuning=[62,57,52,48,43,38],fs=44100;
const ready=new Map();
function decoded(row) {
  if(!ready.has(row.file)) {
    const path=resolve(local,'banks',row.technique==='tasto'?'tasto':'viol',row.file);
    assert.equal(sha(readFileSync(path)),row.sha256);
    const binary=execFileSync('flac',['--decode','--silent','--stdout','--force-raw-format',
        '--endian=little','--sign=signed',path],{maxBuffer:4*1024*1024});
    const pcm=new Int16Array(binary.buffer,binary.byteOffset,binary.length/2);
    assert.ok(Math.abs(pcm.length/fs-row.seconds)<.001);
    const wave=Float32Array.from(pcm,x=>x/32768);
    ready.set(row.file,{sampleRate:fs,getChannelData:()=>wave,file:row.file});
  }
  return ready.get(row.file);
}

function traced() {
  const sources=[];
  const param={setValueAtTime(){},setTargetAtTime(){},linearRampToValueAtTime(){},setValueCurveAtTime(){}};
  const c={
    createGain:()=>({gain:param,connect:n=>n}),
    createBufferSource() {
      const src={playbackRate:{},connect:n=>n,
        start(t,offset){Object.assign(this,{t,offset});},stop(t){this.end=t;}};
      sources.push(src);
      return src;
    }
  };
  const player=new Strings(c,'viol');
  player.notes=manifest.notes;
  const bus={};
  return function contact(note) {
    const [m,on,off,tag]=note;
    const g={course:(tag>>1)&7,layer:(tag>>4)&3,legato:!!(tag&64),open:!!(tag&128),tasto:!!(tag&256)};
    const fret=m-tuning[g.course-1];
    assert.ok(fret>=0 && fret<=7 && (fret===0)===g.open);
    const row=sample(player.notes[m],g);
    player.ready.set(row.file,decoded(row));
    sources.length=0;
    assert.equal(player.note(m,on,off,bus,tag),row.file);
    assert.equal(sources.length,2);
    const [body,tail]=sources;
    const rate=body.playbackRate.value,offset=body.offset;
    assert.equal(body.buffer.file,row.file);
    assert.equal(tail.buffer,body.buffer);
    assert.equal(body.t,on);
    assert.equal(body.end,off);
    assert.equal(rate,sounding('viol',m,g.course)/row.hz);
    const [a,b]=row.loop,period=(b-a)/rate;
    const loop=!!body.loop;
    assert.equal(loop,offset+(off-on)*rate>=b);
    if(loop)assert.deepEqual([body.loopStart,body.loopEnd],row.loop);
    const firstWrap=on+(b-offset)/rate;
    // If an entry skips the start of the loop, the first wrap can expose
    // unheard source time. Require the same source phase to have played once.
    const firstRepeat=Math.max(firstWrap,on+period);
    const repeated=Math.max(0,off-firstRepeat);
    const dry=Math.max(0,tail.t-firstRepeat);
    const wraps=[];
    if(loop)for(let t=firstWrap;t<off;t+=period)wraps.push(t);
    return {note,m,on,off,seconds:off-on,course:g.course,fret,open:g.open,legato:g.legato,
      tasto:g.tasto,direction:tag&1?-1:1,layer:layers[g.layer],file:row.file,sha256:row.sha256,
      recordedLayer:row.layer,sourceDynamic:row.sourceDynamic,recordedCourse:row.recordedCourse??null,
      recordedFret:row.fret??null,positionExact:row.course===g.course && row.fret===fret,
      layerExact:row.layer===layers[g.layer],source:row.source,hz:row.hz,rate,offset,loopBounds:row.loop,
      tailOn:tail.t,tailOffset:tail.offset,period,loop,wraps,repeated,firstRepeat:repeated?firstRepeat:null,
      beforeTail:dry,complete:Math.floor(repeated/period),completeBeforeTail:Math.floor(dry/period)};
  };
}

const cases=[],all=[];
for(const item of native.cases) {
  const contact=traced();
  const rows=item.notes.map((note,i)=>{
    const x=contact(note),grip=item.owners[i];
    const courseIndex=grip.shape.findIndex(([c])=>x.course===c);
    assert.ok(courseIndex>=0);
    const other=item.notes.filter((n,j)=>i!==j && n[1]<x.off && n[2]>x.on);
    const unaccompanied=!other.length;
    const paired=grip.shape.length>1;
    return {...x,name:item.name,index:i,event:grip.event,part:grip.part,paired,courseIndex,
            unaccompanied,echo:grip.echo,stamp:grip.at};
  });
  all.push(...rows);
  cases.push({name:item.name,group:item.group,seed:item.seed,sha256:item.sha256,contacts:rows});
}
write('contacts.json',{session:native.session,bank:native.bank,cases});
console.log('contacts',all.length,'files',ready.size,'loop',all.filter(x=>x.loop).length);
for(const x of all.filter(x=>x.unaccompanied && x.repeated).sort((a,b)=>b.beforeTail-a.beforeTail).slice(0,12)) {
  console.log(x.name,x.index,x.note,x.file,x.offset,x.period,x.wraps,x.beforeTail);
}

const sum=(rows,f)=>rows.reduce((a,r)=>a+f(r),0);
function union(windows) {
  const merged=[];
  for(const [start,end] of windows.sort((a,b)=>a[0]-b[0])) {
    if(!merged.length || start>merged.at(-1)[1])merged.push([start,end]);
    else merged.at(-1)[1]=Math.max(end,merged.at(-1)[1]);
  }
  return merged;
}
function span(windows) {return sum(union(windows),([start,end])=>end-start);}
function stats(rows) {
  const loops=rows.filter(x=>x.loop);
  return {contacts:rows.length,distinctSources:new Set(rows.map(x=>x.file)).size,
    totalContactSeconds:sum(rows,x=>x.seconds),positionExact:rows.filter(x=>x.positionExact).length,
    layerExact:rows.filter(x=>x.layerExact).length,
    bothExact:rows.filter(x=>x.positionExact && x.layerExact).length,
    unknownCourse:rows.filter(x=>x.recordedCourse==null).length,
    mappedElsewhere:rows.filter(x=>!x.positionExact && x.recordedCourse!=null).length,
    unaccompanied:rows.filter(x=>x.unaccompanied).length,stopped:rows.filter(x=>!x.open).length,
    legato:rows.filter(x=>x.legato).length,tasto:rows.filter(x=>x.tasto).length,
    loopContacts:loops.length,loopPresets:new Set(loops.map(x=>x.name)).size,
    loopSources:new Set(loops.map(x=>x.file)).size,
    wraps:sum(loops,x=>x.wraps.length),preTailWraps:sum(loops,x=>x.wraps.filter(t=>t<x.tailOn).length),
    completeRepeats:sum(loops,x=>x.complete),completeBeforeTail:sum(loops,x=>x.completeBeforeTail),
    beforeTailContacts:loops.filter(x=>x.beforeTail>0).length,
    repeatedSeconds:sum(loops,x=>x.repeated),beforeTailSeconds:sum(loops,x=>x.beforeTail),
    beforeTailAtLeast:Object.fromEntries([.1,.25,.5,1,1.5].map(t=>[t,loops.filter(x=>x.beforeTail>=t).length]))};
}
const loops=all.filter(r=>r.loop).sort((a,b)=>b.beforeTail-a.beforeTail);
assert.ok(all.every(r=>r.offset<=r.loopBounds[0] && r.loop===(r.wraps.length>0)));
const byPiece=cases.map(({name,seed,contacts})=>{
  const repeated=contacts.filter(x=>x.loop);
  return {name,seed,...stats(contacts),repeatIndices:repeated.map(x=>x.index),
    wallSeconds:span(repeated.map(x=>[x.firstRepeat,x.off])),
    wallBeforeTail:span(repeated.filter(x=>x.beforeTail>0).map(x=>[x.firstRepeat,x.tailOn]))};
});
const report={session:native.session,bank:native.bank,nativeSHA256:sha(read('native.json')),
  contactsSHA256:sha(read('contacts.json')),sampler:native.manifest['strings.js'],
  auditSHA256:sha(readFileSync(fileURLToPath(import.meta.url))),
  all:stats(all),looped:stats(loops),soloLooped:stats(loops.filter(x=>x.unaccompanied)),
  seconds:sum(native.cases,x=>x.length),wallSeconds:sum(byPiece,x=>x.wallSeconds),
  wallBeforeTail:sum(byPiece,x=>x.wallBeforeTail),byPiece,
  byFile:[...new Set(loops.map(x=>x.file))].map(file=>({file,...stats(all.filter(x=>x.file===file))}))};
write('report.json',report,1);
write('looped.json',loops,1);
console.log(report.looped,'wall',report.wallSeconds,report.wallBeforeTail);
