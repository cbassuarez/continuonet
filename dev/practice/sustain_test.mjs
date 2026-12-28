// Use the exact two mounted Strings implementations including gain envelopes.
import {execFileSync} from 'node:child_process';
import {readFileSync, writeFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {pathToFileURL,fileURLToPath} from 'node:url';
import {resolve} from 'node:path';
import assert from 'node:assert/strict';
import {checkClock} from './sustain_clock.mjs';

const base = fileURLToPath(new URL('../../local/instrument_practice/sustain/',import.meta.url));
const read = file => readFileSync(resolve(base,file));
const load = file => JSON.parse(read(file));
const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const original = await import(pathToFileURL(resolve(base,'inventory/strings.mjs')));
const trial = await import(pathToFileURL(resolve(base,'calibration/strings.mjs')));
const {notes} = load('inventory/manifest.json');
const map = load('calibration/sustain.json');
const wav=read('calibration/sustain.wav');
assert.equal(sha(wav),map.audio);
const fs=44100;
const ready=new Map();
function audio(n,rate=fs) {
  const pcm=new Float32Array(n);
  return {length:n,numberOfChannels:1,duration:n/rate,sampleRate:rate,getChannelData:()=>pcm};
}
function decode(bytes) {
  const values = new Int16Array(bytes.buffer,bytes.byteOffset,bytes.length/2);
  const b=audio(values.length);
  b.getChannelData(0).set(Float32Array.from(values,v=>v/32768));
  return b;
}
const sound=decode(wav.subarray(44));
assert.equal(sound.length,144*map.patch);
const files=new Map(Object.values(notes).flat().map(row=>[row.file,row]));
for(const [file,r] of files) {
  const path=resolve(base,'../banks',r.technique==='tasto'?'tasto':'viol',file);
  assert.equal(sha(read(path)),r.sha256);
  const buf=decode(execFileSync('flac',['-d','-s','-c','--force-raw-format','--endian=little','--sign=signed',path]));
  ready.set(file,buf);
}
function trace(implementation) {
  let sources=[],params=[];
  const c={
    createBuffer(channels,n,rate){assert.equal(channels,1);return audio(n,rate);},
    createGain(){
      const gain={};
      for(const name of ['setValueAtTime','setTargetAtTime','linearRampToValueAtTime','setValueCurveAtTime'])
        gain[name]=(...args)=>params.push([name,...args]);
      return {gain,connect:n=>n};
    },
    createBufferSource(){
      const source={playbackRate:{},connect:n=>n,start(on,offset){Object.assign(this,{on,offset});},
                    stop(off){this.off=off;}};
      sources.push(source);
      return source;
    }
  };
  const player=new implementation.Strings(c,'viol');
  const bus={};
  player.ready=ready;
  player.notes=notes;
  player.sustain={sound,map,cache:new Map()};
  return (note,span)=>{
    sources=[];params=[];
    const [key,on,off,tag]=note;
    const file=player.note(key,on,off,bus,tag,span);
    assert.equal(sources.length,2);
    const [body,tail]=sources;
    assert.equal(body.buffer,tail.buffer);
    assert.ok(player.sustain.cache.size<=12);
    return {file,body,tail,params};
  };
}
const sum = (values,key)=>values.reduce((a,x)=>a+x[key],0);
const results=[];
for (const seed of [71102,71107]) {
  const bank=load('inventory/'+(seed===71102?'':'seed-71107/')+'contacts.json');
  const changes=[], replayChanges=[];
  let count=0,unchanged=0;
  for(const piece of bank.cases) {
    const before=trace(original),after=trace(trial),saved=trace(trial);
    for(const [i,n] of piece.contacts.entries()) {
      count++;
      const a=before(n.note),b=after(n.note);
      assert.equal(a.file,n.file);
      assert.equal(b.file,n.file);
      for (const k of ['on','off','offset']) assert.equal(a.body[k],b.body[k]);
      assert.equal(a.tail.on,b.tail.on);
      assert.equal(a.body.playbackRate.value,b.body.playbackRate.value);
      assert.equal(a.tail.playbackRate.value,b.tail.playbackRate.value);
      assert.equal(a.body.offset,n.offset);
      assert.equal(!!a.body.loop,n.loop);
      const fix=trial.sustainInfo(b.body.buffer);
      // Time quantization in an address is 5 ms. A contact sitting right
      // on a splice boundary might choose another length after a reload.
      const round=t=>Math.round(t*200)/200;
      const q=saved([n.m,round(n.on),round(n.off),n.note[3]]);
      assert.equal(q.file,b.file);
      const replay=trial.sustainInfo(q.body.buffer);
      if (fix?.extension!==replay?.extension) replayChanges.push({
        name:piece.name,i,file:n.file,live:fix?.extension,saved:replay?.extension
      });
      if (!fix) {
        assert.equal(a.body.buffer,b.body.buffer);
        assert.equal(a.tail.offset,b.tail.offset);
        assert.deepEqual(a.params,b.params);
        assert.equal(!!a.body.loop,!!b.body.loop);
        unchanged++;
      } else {
        assert.ok(n.loop && !b.body.loop);
        assert.equal(fix.file,n.file);
        assert.ok(fix.extension/n.rate < n.repeated + 1e-6);
        const y=b.body.buffer.getChannelData(0),x=a.body.buffer.getChannelData(0);
        const extra=Math.round(fix.extension*fs);
        assert.equal(y.length,x.length+extra);
        assert.ok(Math.abs(b.tail.offset*fs-Math.round(b.tail.offset*fs))<1e-8);
        const edge=files.get(n.file).release;
        assert.ok(Math.abs(b.tail.offset-fix.extension-edge+.055*n.rate)<=.65/n.hz+.00006);
        // Unchanged start, restored body and byte-identical recorded decay.
        const first=Math.min(map.files[n.file].patch,Math.round((fix.seam??Infinity)*fs));
        assert.deepEqual(x.subarray(0,first),y.subarray(0,first));
        const release=Math.round((edge-.08)*fs);
        assert.deepEqual(x.subarray(release),y.subarray(release+extra));
        for (let k=0;k<y.length;k++) assert.ok(Number.isFinite(y[k])&&Math.abs(y[k])<=1);
        const stop=n.offset+n.rate*n.seconds;
        assert.ok(stop<edge+fix.extension);
        assert.ok(fix.seam===null || fix.seam>n.offset+.10);
        assert.deepEqual(a.params.filter(p=>p[0]!=='setValueCurveAtTime'),
                         b.params.filter(p=>p[0]!=='setValueCurveAtTime'));
      }
      if (n.loop) changes.push({name:piece.name,i,file:n.file,old:n.repeated,
        now:fix?fix.extension/n.rate:n.repeated,choice:fix?(fix.extension?'extend':'original'):'fallback',
        cycles:n.completeBeforeTail,info:fix});
    }
  }
  const group={seed,count,unchanged,totalLoops:changes.length,original:changes.filter(c=>c.choice==='original').length,
    extend:changes.filter(c=>c.choice==='extend').length,retained:changes.filter(c=>c.choice==='fallback').length,
    repeated:sum(changes,'old'),after:sum(changes,'now'),beforeCycles:sum(changes,'cycles'),
    retainedCycles:sum(changes.filter(c=>!c.info),'cycles'),replayChanges};
  console.log(group);
  assert.deepEqual(replayChanges,[]);
  results.push({...group,changes});
}
writeFileSync(resolve(base,'calibration/compared.json'),JSON.stringify(results,null,2)+'\n');
await checkClock(base,load,()=>trace(trial),trial.sustainInfo);
