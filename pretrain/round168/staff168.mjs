// Exercise the actual score and transport helpers on supplied Play traffic and new schedules.
// This is silent model/notation verification. No audio files are collected or rendered.
import { readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import assert from 'node:assert/strict';

const lab = resolve(process.env.CONTINUONET_SITE || '../cbassuarez.github.io', 'public/labs/continuonet');
const use = file => import(pathToFileURL(resolve(lab, file)));
const { open } = await use('address.js'), { characterOf } = await use('character.js');
const { midiOf, signature, voicing, write } = await use('music.js');
const { inWriting, pack, unpack } = await use('take.js');
const { Performance } = await use('audio.js');
const traffic = JSON.parse(readFileSync('local/round166/chaconne-8845.json'));
const piece = open(new URLSearchParams(new URL(traffic.address).hash.slice(1)));
const sig = signature(piece.key), count = piece.notes.length, target = 3;
const fourth = voicing(piece.notes,target,sig).flat().map(n=>n.pc);
assert.deepEqual([...fourth].sort((a,b)=>a-b), [0,5,9]);
assert.equal(midiOf(piece.notes[target],sig),41);
const silent = () => ({notes:[],bass:[],rounds:[],length:0,now:-1,tick(){}});
function schedule(mine, response) {
  const d = response.join29.pause_ms / 1000;
  const shifted = !d ? response : {...response,length:response.length+d,
    bass:response.bass.map(t=>t+d), notes:response.notes.map(([m,a,b,u])=>[m,a+d,b+d,u])};
  Performance.prototype.add.call(mine,shifted,{count,rounds:1,last:false});
}
function notation(response) {
  const t=silent();
  schedule(t,response);
  const take={notes:t.notes,bass:t.bass.map(([b])=>b),length:t.length,rounds:1};
  const replay=unpack(pack(take),piece);
  assert.ok(replay);
  const read = x => inWriting(x,piece)[target].map(({m,step,alter,sign})=>{
    assert.equal(midiOf({step,acc:alter},sig),m);
    return [m,step,alter,sign];
  });
  const marks=read(take),again=read(replay);
  const byPitch = items => [...items].map(m=>m[0]).sort((a,b)=>a-b);
  assert.deepEqual(byPitch(marks),byPitch(again));
  const a=take.bass[target],b=take.bass[target+1];
  const carried=take.notes.filter(([m,on,off])=>on<a&&off>a).map(n=>n[0]);
  const fresh=take.notes.filter(([m,on])=>on>=a&&on<b&&m!==41).map(n=>n[0]);
  return {seed:response.seed,marks,again,carried,fresh};
}
const clock=silent();
for(const res of traffic.replies)schedule(clock,res);
let clockError=0;
traffic.keys.forEach(([m,a,b,v],i)=>{
  const [n,c,d,w]=clock.notes[i];
  assert.equal(m,n);assert.equal(v,w);
  clockError=Math.max(clockError,Math.abs(a-c),Math.abs(b-d));
});
assert.ok(clockError<1e-10,'Sampler and worker times differ '+clockError);
const result={score:write(piece),character:characterOf(piece),fourth,keys:traffic.keys.length,
  scheduled:clock.notes.length,clockError,actual:traffic.replies.map(notation)};
for (const file of process.argv.slice(2)) {
  const {mode,responses}=JSON.parse(readFileSync(file));
  result[mode]=responses.map(notation);
}
writeFileSync('local/round168/notation.json',JSON.stringify(result,null,1));
console.log(result.keys,result.scheduled,result.fourth,result.actual.map(r=>[r.seed,r.fresh,r.carried]));
