import test from 'node:test';
import assert from 'node:assert/strict';
import {bookmark,cue,labelAt,retrace} from './position.mjs';

test('earlier takes fall back to heard time, rewound takes preserve the cursor',()=>{
  const run={length:96,heardUntil:18.4898};
  assert.equal(labelAt(bookmark(run)), '0:18.49');
  assert.equal(bookmark({...run,playhead:6}), 6);
  assert.equal(bookmark({...run,playhead:21}), run.heardUntil);
  assert.equal(labelAt(59.999), '1:00.00');
});

test('a held chord starts silently before the cursor in the original time base',()=>{
  const notes=[[48,0,1],[52,1,4],[55,1.5,2],[57,2,4],[60,3,5]];
  const times=[];
  const gain={setValueAtTime:(v,t)=>times.push([v,t]),linearRampToValueAtTime:(v,t)=>times.push([v,t])};
  const mine={bus:{gain},start:100};
  cue(mine,{notes,bass:[0,1,2,3],length:5,resumeAt:2.5});
  assert.equal(mine.resumeAt,2.5);
  assert.equal(mine.shown,2);
  assert.equal(mine.next,1);
  assert.equal(mine.start+notes[1][1],100);
  assert.deepEqual(times,[[0,0],[0,101.5],[1,101.508]]);
});

test('an onset at the cursor plays once, including after a rest',()=>{
  const mine={bus:{gain:{setValueAtTime(){},linearRampToValueAtTime(){}}},start:5};
  cue(mine,{notes:[[48,0,1],[50,2,3]],bass:[0,1,2],length:3,resumeAt:2});
  assert.equal(mine.next,1);
  assert.equal(mine.start+2,5);
  const untouched={};
  cue(untouched,{resumeAt:0,length:5});
  assert.deepEqual(untouched,{});
});

test('retrace passes through earlier columns and keeps the original contacts',()=>{
  const run={notes:[[48,0,1],[50,1,2]],bass:[[0,0,1],[1,1,1],[2,0,2],[3,1,2]],length:4};
  const seen=[];
  retrace((w,f,p)=>{seen.push(p.now);assert.equal(p.notes,run.notes);},[],{},run,{},2.5);
  assert.deepEqual(seen,[1-.021,2-.021,2.5]);
});
