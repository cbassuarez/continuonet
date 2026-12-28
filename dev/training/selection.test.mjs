import {test} from 'node:test';
import assert from 'node:assert/strict';
import {indices, select} from './selection.mjs';

const run = {
  notes:[[49,0,1.5,0],[61,0,.3,0],[65,.4,.6,0],[67,.8,.98,0],[60,1,1.6,0],[72,2,2.1,0]],
  targets: [0,1,2].map(i=>({kind:'measure',start:i,round:i===2?2:1,measure:i%2+1})),
};

test('a concave loop skips an intervening note and the simultaneous bass',()=>{
  const heads=[[10,40],[10,10],[20,12],[30,10]].map(([x,y],index)=>({x,y,index}));
  const path=[[5,1],[35,1],[35,18],[25,18],[25,6],[15,6],[15,18],[5,18]];
  assert.deepEqual(indices(path,heads),[1,3]);
  assert.deepEqual(indices(path.toReversed(),heads.toReversed()),[1,3]);
  assert.deepEqual(indices([[0,0],[1,1]],heads),[]);
  assert.equal(select(run,[]),undefined);
});

test('the same tied contact counts only once, even at different positions',()=>{
  const heads=[{index:0,x:3,y:4},{index:0,x:9,y:4},{index:1,x:3,y:1}];
  assert.deepEqual(indices([[1,3],[12,3],[12,5],[1,5]],heads),[0]);
  const t=select(run,[0]);
  assert.equal(t.end,1.5);
  assert.equal(t.scope,'notes');
  assert.equal(select({...run,targets:[...run.targets,t]},[0]),t);
});

test('faded and fresh notes can form a transition without filling any gaps',()=>{
  const t=select(run,[1,5]);
  assert.deepEqual([t.round,t.measure,t.scope,t.noteIndices],[1,1,'transition',[1,5]]);
  assert.equal(select(run,[4]).measure,2);
  assert.equal(select(run,[5]).round,2);
});
