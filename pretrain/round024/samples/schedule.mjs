// Invoke the installed keyboard scheduler with local decoded samples and a test sink.
import assert from 'node:assert/strict';
import {readFileSync, writeFileSync, statSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
import {fileURLToPath, pathToFileURL} from 'node:url';
import {resolve} from 'node:path';
import {load24} from './load24.mjs';

const root = fileURLToPath(new URL('../../../', import.meta.url));
const dir = resolve(root, 'local/round024/samples');
const site = resolve(process.env.CONTINUONET_SITE || resolve(root, '../cbassuarez.github.io'), 'public/labs/continuonet');
const {Keyboard} = await import(pathToFileURL(resolve(site, 'audio.js')));
const read = path => JSON.parse(readFileSync(path, 'utf8'));
const map = read(resolve(site, 'instrument.json'));
const trials = read(resolve(dir, 'demand.json'));
const memo = new Map(), sr = 44100;
function asset(name) {
  assert.match(name, /^(?:(?:organ8|organ4|release|harpsichord)-[0-9]+\.mp3|room\.flac)$/);
  return resolve(site,'samples',name);
}
function decode(name) {
  if (memo.has(name)) return memo.get(name);
  const bytes = execFileSync('ffmpeg', ['-nostdin','-v','error','-threads','1','-filter_threads','1',
      '-i',asset(name),'-ar',String(sr),'-ac','2','-f','f32le','-'], {maxBuffer: 8*1024*1024});
  const samples = new Float32Array(bytes.buffer,bytes.byteOffset,bytes.length/4);
  const ch = [new Float32Array(samples.length/2), new Float32Array(samples.length/2)];
  for (let j=0;j<samples.length;j++) ch[j%2][j>>>1] = samples[j];
  const result = {name, sampleRate:sr, numberOfChannels:2, seconds:ch[0].length/sr,
                  getChannelData:c=>ch[c]};
  memo.set(name,result);
  return result;
}
const decoded = new Map();
function clone(name) {
  // seal() touches the loop once. Never cross-fade the same decoded root twice.
  if (!decoded.has(name)) {
    const x = decode(name);
    if (!name.startsWith('organ')) return x;
    const channel = [x.getChannelData(0).slice(),x.getChannelData(1).slice()];
    decoded.set(name,{...x, getChannelData:c=>channel[c]});
  }
  return decoded.get(name);
}
const sealed = new Set();
function keyboard(organ) {
  const board = Object.create(Keyboard.prototype);
  const requests = new Set(), starts = [], matches = [];
  const param = {setValueAtTime(){},setTargetAtTime(){},setValueCurveAtTime(){},linearRampToValueAtTime(){}};
  const context = {
    createGain:()=>({gain:param,connect(){},disconnect(){}}),
    createBufferSource:()=>({playbackRate:{},connect:node=>node,stop(){},start(t,offset=0){
      const {name,seconds} = this.buffer;
      assert.ok(t>=0 && Number.isFinite(t) && offset>=0 && offset<seconds);
      starts.push([name,this.playbackRate.value,t,offset]);
    }})
  };
  Object.assign(board,{context, input:{}, organ, map:map.keys, pipes:map.pipes,
    requests, starts, matches, async buffer(name){requests.add(name); return clone(name);},
    seal(x,pipe){
      if (!sealed.has(x.name)) {
        Keyboard.prototype.seal.call(this,x,pipe);
        sealed.add(x.name);
      }
    },
    join(...args){
      const pair = Keyboard.prototype.join.apply(this,args);
      matches.push(pair[1]);
      return pair;
    }
  });
  return board;
}
function bytes(s) { return [...s].reduce((n,k)=>n+statSync(asset(k)).size,0); }
async function run(ins,take) {
  const organ = ins==='organ', wide=keyboard(organ), small=keyboard(organ);
  const notes = take.notes;
  await wide.load(new Set(notes.map(n=>n[0])),notes.some(n=>n[3]));
  await load24(small,notes);
  const used = new Set(organ?[]:['room.flac']);
  const expected = new Set(used);
  const releases = [];
  for (const [m,on,off,octave] of notes) {
    const ranks = organ?(octave?['organ8','organ4']:['organ8']):['harpsichord','release'];
    for (const rank of ranks) expected.add(map.keys[m][rank][0]+'.mp3');
    small.starts.length = 0;
    small.matches.length = 0;
    small.note(m,on,off,octave);
    for (const [name] of small.starts) {
      assert.ok(wide.requests.has(name) && small.requests.has(name));
      used.add(name);
    }
    if (!organ) {
      assert.equal(small.starts.length,2+octave);
      assert.equal(small.starts.at(-1)[2],off);
      continue;
    }
    assert.equal(ranks.length,small.matches.length);
    for (const [j,rank] of ranks.entries()) {
      const [name,rate] = map.keys[m][rank];
      const hits = small.starts.filter(r=>r[0]===name+'.mp3');
      const match = small.matches[j];
      assert.ok(match>=-1 && match<=1.000001);
      assert.equal(hits.length,(off-on)<.5 && match<.86?1:2);
      releases.push({m,rank,name,ms:(off-on)*1000,match,recorded:hits.length===2,
                     loop:(off-on-Math.min(.045,(off-on)/4)-Math.min(.075,(off-on)/2))*rate>map.pipes[name].loop[1]});
    }
  }
  assert.deepEqual(expected,used);
  assert.deepEqual(used,small.requests);
  return {standard:[wide.requests.size,bytes(wide.requests)],exact:[used.size,bytes(used)],releases};
}
const cases=[];
for (const trial of trials) {
  const ins = trial.id[2], row={id:trial.id, reference:await run(ins,trial.reference)};
  if (trial.offer) row.offer=await run(ins,trial.offer);
  cases.push(row);
}
// Verify partial loading when later notes request 4′ for a key already in the buffer.
const b = keyboard(true);
const all=Array.from({length:51},(_,j)=>[j+35,0,1,0]);
await load24(b,all);
assert.equal(b.requests.size,25);
await load24(b,all.map(n=>[...n.slice(0,3),1]));
assert.equal(b.requests.size,50);
for (const [m] of all) b.note(m,0,1,1);
const h=keyboard(false);
await load24(h,all);
assert.equal(h.requests.size,51);
for (const [m] of all) h.note(m,0,1,0);
await assert.rejects(load24(h,[[34,0,1,0]]),RangeError);
await assert.rejects(load24(b,[[60,0,1]]),TypeError);
const lengths = Object.fromEntries([...memo].map(([name,x])=>[name,x.seconds]));
writeFileSync(resolve(dir,'schedule.json'),JSON.stringify({cases,lengths,sr})+'\n');
console.log(cases.length,'scheduled controls,',cases.filter(c=>c.offer).length,'redistributions,',memo.size,'assets');
