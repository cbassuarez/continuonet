// Compare exactly the shared statements, then the return from the two actual timelines.
import {render} from '../round104/listen.mjs';
import assert from 'node:assert/strict';
await render(async({old,current,study,record,play,save,silence,difference,version})=>{
  const name=s=>'source-r'+version+'-'+s;
  const path=s=>'continuonet-r'+version+'-'+s;
  const instrument='harpsichord';
  const [x,y]=['early','late'].map(s=>current.takes[name(s)].take);
  const middle=take=>{
    const start=take.bass[8],end=take.bass[24];
    return take.notes.filter(n=>n[1]>=start&&n[1]<end)
      .map(([m,a,b,k])=>[m,a-start,b-start,k]);
  };
  const [left,right]=[x,y].map(middle);
  assert.equal(left.length,right.length);
  record.roundoff=Math.max(...left.flatMap((n,i)=>n.map((u,k)=>Math.abs(u-right[i][k]))));
  assert.ok(record.roundoff<1e-10);
  const clips=[];
  for(const [s,t] of [['early',x],['late',y]]){
    const full=await play(t,0,t.length+.65,instrument);
    const at=t.bass[24];
    const cue=t.bass[22];
    const tail=await play(t,cue,t.length+.65,instrument);
    clips.push(tail);
    record.windows.push({name:s,at,cue,duration:t.length,shared:middle(t).length});
    await save(path(s),[full]);
    console.log(s,at,t.length);
  }
  await save(path('return'),[clips[0],silence(.7),clips[1]]);
  const aligned=[x,y].map(t=>{
    const offset=t.bass[16],start=t.bass[8];
    return {...t,notes:t.notes.filter(n=>n[1]>=start).map(([m,a,b,k])=>[m,a-start,b-start,k]),
      cue:offset-start,end:t.bass[24]-start};
  });
  const timeline=await Promise.all(aligned.map(t=>play(t,0,27,instrument)));
  const unchanged=difference(...timeline,0,Math.min(...aligned.map(t=>t.end))-.02);
  const returnDelta=difference(...timeline,aligned[0].end+2,26);
  assert.ok(unchanged.rms<1e-5&&returnDelta.rms>1e-4);
  record.control={unchanged,returnDelta};
  for (const s of ['italian','folia']){
    const a=old.takes[name(s)].take,b=current.takes[name(s)].take,end=Math.min(a.length,b.length,15);
    const [u,v]=await Promise.all([a,b].map(t=>play(t,0,end,instrument)));
    const runs=study.cases[name(s)].runs;
    const results=runs.map(([i,k,start,stop])=>difference(u,v,start/1000,stop/1000));
    assert.ok(results.every(r=>r.rms>1e-4));
    await save(path(s),[await play(b,0,b.length+.72,instrument)]);
    record.windows.push({name:s,runs,changes:results});
    console.log(s,results.map(r=>r.relative));
  }
});
