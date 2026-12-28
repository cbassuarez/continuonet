// Offline test of the assembled module. No browser, network or on-disk PCM.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';

const { code, file, path, pcm, rate, row, release, sustain, patch } =
  JSON.parse(readFileSync(0, 'utf8'));
const digest = bytes => createHash('sha256').update(bytes).digest('hex');
const wave = string => {
  const b=Buffer.from(string,'base64');
  return new Float32Array(b.buffer,b.byteOffset,b.length/4);
};
const bytes=readFileSync(path);
assert.equal(digest(bytes),row.sha256);
const copy=() => Uint8Array.from(bytes).buffer;
const api=await import('data:text/javascript;base64,'+Buffer.from(
  code+'\nexport {decodeBowSample,releaseAt,sustainStroke};').toString('base64'));
const buffer=(x,fs=rate,channels=1)=>({
  numberOfChannels:channels,sampleRate:fs,length:x.length,duration:x.length/fs,
  getChannelData(i){assert.equal(i,0);return x;}
});
const src=wave(pcm), original=buffer(src), hash=digest(src);
let calls=0;
const context={
  createBuffer(channels,n,fs){assert.equal(channels,1);return buffer(new Float32Array(n),fs);},
  async decodeAudioData(){calls++;return original;}
};
// Exercise actual load and pending-cache path. The audio decoder is represented
// by PCM decoded separately from the very same verified FLAC.
const player=Object.assign(Object.create(api.Strings.prototype),{
  c:context,kind:'viol',ready:new Map(),pending:new Map(),
  manifest:Promise.resolve({notes:{45:[row]}}),sustainLoad:Promise.resolve(),
  async get(name){assert.equal(name,file);return {arrayBuffer:copy};}
});
await player.load(new Set([45]));
await player.load(new Set([45]));
const fixed=player.ready.get(file);
assert.equal(calls,1);
assert.notEqual(original,fixed);
assert.equal(fixed.sampleRate,original.sampleRate);
assert.equal(fixed.length,original.length);
assert.equal(fixed.numberOfChannels,original.numberOfChannels);
assert.equal(digest(src),hash);
const y=fixed.getChannelData(0);
const changed=[];
for (let i=0;i<src.length;i++) if (src[i]!==y[i]) changed.push(i);
const start=changed[0],stop=changed.at(-1)+1;
assert.ok(start>=Math.floor(67840*rate/44100) && stop<=Math.ceil(67980*rate/44100));
const negative=[];
async function untouched(why, decoded, name=file, b=copy()){
  const c={...context,decodeAudioData:async()=>decoded};
  assert.equal(await api.decodeBowSample(c,name,b),decoded,why);
  negative.push(why);
}
const wrong=copy();
new Uint8Array(wrong)[100]^=1;
await untouched('wrong bytes',original,file,wrong);
await untouched('other layer',original,file.replace('-mf.', '-f.'));
await untouched('previous D3 repair',original,'viol-ord-Cs3-mf.flac');
await untouched('different channels',buffer(src,rate,2));
await untouched('wrong duration',buffer(src.subarray(0,src.length-16)));
await untouched('wrong shape',buffer(new Float32Array(src.length)));
await untouched('unsupported rate',buffer(src,32000));
await untouched('already corrected',fixed);
const stored=Object.getOwnPropertyDescriptor(globalThis,'crypto');
if (stored?.configurable) {
  try {
    Object.defineProperty(globalThis,'crypto',{value:null,configurable:true});
    await untouched('no WebCrypto',original);
  } finally {
    Object.defineProperty(globalThis,'crypto',stored);
  }
}
const releaseChecks=[];
const held=[];
if(rate===44100){
  for(const [at,width] of release){
    const a=api.releaseAt(original,row,at,width,false);
    const b=api.releaseAt(fixed,row,at,width,false);
    assert.deepEqual(a,b);
    releaseChecks.push(a[0]);
  }
  const sound=buffer(wave(patch));
  for (const seconds of [3.8,4.1,4.4]) {
    const read=b=>api.sustainStroke({map:sustain,sound,cache:new Map()},context,row,b,
                                  .034,.9993111491203308,seconds,seconds);
    const a=read(original),b=read(fixed);
    assert.equal(Boolean(a),Boolean(b));
    if(!a) continue;
    assert.deepEqual(a.row,b.row);
    assert.deepEqual(api.sustainInfo(a.buffer),api.sustainInfo(b.buffer));
    const before=a.buffer.getChannelData(0),after=b.buffer.getChannelData(0);
    const difference=[];
    for(let i=0;i<before.length;i++)if(before[i]!==after[i])difference.push(i);
    assert.deepEqual(difference,changed);
    held.push({seconds,frames:difference.length,info:api.sustainInfo(b.buffer)});
  }
  assert.ok(held.length>=2);
}
assert.equal(digest(src),hash);
process.stdout.write(JSON.stringify({rate,source:hash,corrected:digest(y),changed:changed.length,
  start,stop,patch:Array.from(y.subarray(start,stop)),negative,releaseChecks,held}));
