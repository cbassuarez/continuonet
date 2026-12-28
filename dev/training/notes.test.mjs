import test from 'node:test';
import assert from 'node:assert/strict';
import { contactOf, bassOf, tagBass, tagUpper } from './notes.mjs';

function take() {
  return { rounds:[0,2], bass:[[0,0,1],[1,1,1],[2,0,2],[3,1,2]],
    notes:[[48,0,.9,0],[65,.04,.96,0],[50,1,1.9,0],[67,1.2,1.75,0],
           [71,1.99,2.4,0],[48,2,2.9,0],[65,2.04,2.7,0],[50,3,3.9,0]] };
}

test('faded previous-round heads and tied bass fragments keep their exact contacts', () => {
  const run=take();
  const written=[
    Object.assign([{contact:run.notes[6]}], {round:2}),
    Object.assign([{contact:run.notes[3],past:true}], {round:1}),
  ];
  tagUpper(written,run);
  assert.deepEqual(written.map(c=>c[0].scheduleHit),[{index:6,round:2},{index:3,round:1}]);
  const nodes=[0,1,1].map(i=>({dataset:{bassColumn:String(i)}}));
  const staff={querySelectorAll:()=>nodes};
  tagBass(staff,written,run,i=>[48,50][i]);
  assert.deepEqual(nodes.map(n=>[n.dataset.noteIndex,n.dataset.round]),[['5','2'],['2','1'],['2','1']]);
  tagBass(staff,[],run,()=>null);
  assert.ok(nodes.every(n=>!('noteIndex'in n.dataset)&&!('round'in n.dataset)));
});

test('real onset wins over the 20 ms display lookahead and over release time',()=>{
  const run=take();
  assert.deepEqual(contactOf(run,run.notes[4]),{index:4,round:1});
  assert.deepEqual(contactOf(run,structuredClone(run.notes[5])),{index:5,round:2});
  assert.equal(contactOf(run,[65,2.041,2.7,0]),undefined);
});

test('same-pitch collisions retain distinct direct strikes, copied ambiguity is omitted',()=>{
  const run=take();
  const a=run.notes[7];
  assert.deepEqual(bassOf(run,1,2,50),{index:7,round:2});
  run.notes.push([...a]);
  assert.equal(bassOf(run,1,2,50),undefined);
  assert.equal(contactOf(run,[...a]),undefined);
  assert.deepEqual(contactOf(run,a),{index:7,round:2});
  assert.deepEqual(contactOf(run,run.notes[8]),{index:8,round:2});
  assert.equal(bassOf(run,0,2,null),undefined);
  assert.equal(bassOf(run,0,2,49),undefined);
});

test('appending a streamed schedule or restoring a filtered round does not renumber strikes',()=>{
  const run=take();
  contactOf(run,run.notes[0]);
  run.bass.push([4.06,0,3]);run.rounds.push(4.06);
  run.notes.push([48,4.06,5,0],[70,4.16,4.98,1]);
  assert.deepEqual(bassOf(run,0,3,48),{index:8,round:3});
  const filtered=run.notes.filter(n=>n[1]>=4);
  assert.deepEqual(contactOf(run,filtered[1]),{index:9,round:3});
  assert.deepEqual(contactOf(run,structuredClone(filtered[1])),{index:9,round:3});
  assert.equal(contactOf(run,[70,4.16,4.98,0]),undefined);
  run.notes=run.notes.slice(0,8);
  assert.equal(contactOf(run,filtered[1]),undefined);
});
