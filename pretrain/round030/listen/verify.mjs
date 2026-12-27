// Independent replay checks. Keep worker time exact until the site's 5 ms codec.
import assert from 'node:assert/strict';

const compare=(a,b)=>a[1]-b[1]||a[0]-b[0]||a[2]-b[2];
const ordered=notes=>notes.slice().sort(compare);
const before=(a,b)=>a<b-1e-8;
const same=(a,b)=>assert.ok(Math.abs(a-b)<1e-8,'time '+a+' vs '+b);
const eqDigest=/^[a-f0-9]{64}$/;

function drift(a,b){
  assert.equal(a.notes.length,b.notes.length);
  assert.equal(a.bass.length,b.bass.length);
  const x=ordered(a.notes),y=ordered(b.notes);
  let err=Math.max(Math.abs(a.length-b.length),...a.bass.map((v,i)=>Math.abs(v-b.bass[i])));
  x.forEach(([m,t,u,k],i)=>{
    const [p,v,w,h]=y[i];
    assert.ok(u>t&&w>v);
    assert.equal(m,p);
    assert.equal(k,h);
    err=Math.max(err,Math.abs(t-v),Math.abs(u-w));
  });
  return err;
}

function clock(tempo,tick){
  let total=0;
  for(const [i,[a,u]] of tempo.entries()){
    if(a>=tick)break;
    total+=(Math.min(tick,tempo[i+1]?.[0]??tick)-a)*u;
  }
  return total/960000000;
}

export async function replay(source,pair,run){
  const {requests,take}=source;
  assert.equal(requests.length,pair.lag/4+1);
  const schedule={notes:[],bass:[],length:0},stages=[],hands=[];
  let after=null,history,recall;
  for(const [i,cfg] of requests.entries()){
    const last=i===requests.length-1, keep=last?null:4;
    assert.ok(cfg.continuation&&!Object.hasOwn(cfg.continuation,'after'));
    assert.equal(cfg.continuation.keep??null,keep);
    if(last)assert.deepEqual(cfg.continuation.recall,{event:1,lag:pair.lag,mode:'full'});
    const result=await run({...cfg,continuation:{...cfg.continuation,after}});
    assert.ok(result&&!result.error,result?.error);
    const {join29:j,sha256,seed,notes,bass}=result;
    assert.equal(seed,cfg.seed);
    assert.match(sha256,eqDigest);
    assert.equal(j.source,sha256);
    assert.equal(j.before,after?.digest??null);
    assert.equal(j.keep,keep);
    assert.ok(Number.isInteger(j.pause_ms)&&j.pause_ms>=0&&j.pause_ms<=80);
    if(last){
      history=after.body.history30;
      assert.equal(history.length,pair.lag);
      recall=j.recall;
      assert.equal(recall.status,'offered');
      assert.deepEqual(recall.request,cfg.continuation.recall);
      assert.equal(recall.source_flag,history[pair.cue].x[0]+.5);
    }
    after=j.after;
    assert.match(after.digest,eqDigest);
    const {body}=after;
    assert.equal(body.stages,i+1);
    assert.equal(body.instrument,pair.instrument);
    assert.equal(body.closed,last);
    assert.deepEqual(body.starts,[0]);
    const {tempo,cut,rows}=body.physical;
    const start=schedule.length+j.pause_ms/1000;
    const end=last?result.length:bass[keep];
    assert.equal(bass.length,last?5:6);
    same(clock(tempo,cut),end);
    const ticks=rows.filter(r=>r.track===0).map(r=>r.tick).sort((a,b)=>a-b);
    const retained=bass.slice(0,keep??bass.length);
    assert.equal(ticks.length,retained.length);
    retained.forEach((v,n)=>same(clock(tempo,ticks[n]),v));
    schedule.bass.push(...retained.map(v=>v+start));
    const kept=notes.filter(n=>last||n[1]<end-.01).map(([m,a,b,h])=>[m,a,Math.min(end,b),h]);
    assert.equal(kept.length,j.notes);
    assert.equal(rows.length,kept.length);
    const recorded=ordered(rows.map(r=>[r.pitch,clock(tempo,r.tick),clock(tempo,r.end)]));
    ordered(kept).forEach(([m,t,u,h],n)=>{
      assert.equal(m,recorded[n][0]); same(t,recorded[n][1]); same(u,recorded[n][2]);
      schedule.notes.push([m,t+start,u+start,h]);
    });
    for(const r of rows){
      const local=ticks.findLastIndex(t=>t<=r.tick);
      assert.ok(local>=0);
      hands.push({event:i*4+local,stage:i,...r});
    }
    schedule.length=start+end;
    stages.push({seed,sha256,before:j.before,after:after.digest,notes:j.notes,
      start,stop:schedule.length,pause_ms:j.pause_ms,mode:j.mode,tempo});
  }
  const error=drift(schedule,take);
  assert.ok(error<1e-8,'worker to native drift '+error);
  return {schedule,hands,stages,error,history,recall};
}

export function checkDecoded(native,decoded){
  // Compare as a multiset after quantization. Different native onsets can collapse.
  const ms=t=>Math.round(t*200)/200;
  const expected={notes:native.notes.map(([m,t,u,h])=>[m,ms(t),ms(u),h]),
    bass:native.bass.map(ms),length:ms(native.length)};
  assert.equal(drift(expected,decoded),0);
  return Math.max(Math.abs(native.length-decoded.length),
    ...native.bass.map((v,i)=>Math.abs(v-decoded.bass[i])),
    ...native.notes.flatMap(([,t,u])=>[Math.abs(t-ms(t)),Math.abs(u-ms(u))]));
}

function earlier(t,cue,event){
  const [a,b,cut]=[cue,cue+1,event].map(i=>t.bass[i]);
  return ordered(t.notes.filter(([,on])=>before(on,a)||(!before(on,b)&&before(on,cut))));
}

export function comparePair(pair,arms,decoded){
  const {cue,event,lag}=pair;
  assert.ok(cue===1&&[8,16].includes(lag)&&event===lag+cue);
  const [a,b]=arms;
  assert.equal(a.recall.reference,b.recall.reference);
  assert.deepEqual(a.recall.last,b.recall.last);
  assert.notEqual(a.recall.delta,b.recall.delta);
  const flags=arms.map(p=>p.recall.source_flag);
  assert.deepEqual([...flags].sort(),[0,1]);
  const muted=p=>p.history.map((r,i)=>i===cue?{...r,x:[0,...r.x.slice(1)]}:r);
  assert.deepEqual(muted(a),muted(b),'different history outside the single activity bit');
  const sameTimes=(x,y)=>{
    assert.equal(x.bass.length,y.bass.length);
    x.bass.slice(0,event+2).forEach((t,i)=>same(t,y.bass[i]));
    assert.deepEqual(earlier(x,cue,event),earlier(y,cue,event),'earlier or intervening keys');
  };
  sameTimes(a.schedule,b.schedule);sameTimes(...decoded);
  for(const [i,v] of a.stages.entries()){
    const other=b.stages[i];
    assert.equal(v.seed,other.seed);
    assert.deepEqual(v.tempo,other.tempo);
    assert.equal(v.pause_ms,other.pause_ms);
    if(i>0&&i<a.stages.length-1)assert.equal(v.sha256,other.sha256);
  }
  const rows=(p,predicate)=>p.hands.filter(predicate).sort((u,v)=>
    u.stage-v.stage||u.tick-v.tick||u.track-v.track||u.pitch-v.pitch);
  const prior=p=>rows(p,r=>r.event<event&&(r.event!==cue||r.track!==2));
  assert.deepEqual(prior(a),prior(b),'earlier assignments or transfers');
  const active=(p,i)=>rows(p,r=>r.event===i&&r.track===2);
  assert.notDeepEqual(active(a,cue),active(b,cue));
  const pitches=arms.map(p=>[...new Set(active(p,event).map(r=>r.pitch))].sort((m,n)=>m-n));
  assert.notDeepEqual(...pitches,'target upper attack pitches');
  const savedPitches=decoded.map(t=>[...new Set(t.notes.filter(([,on])=>
    on>=t.bass[event]&&on<t.bass[event+1]).map(n=>n[0]))].sort((m,n)=>m-n));
  assert.notDeepEqual(...savedPitches,'saved target pitches');
  return {pitches,savedPitches,flags,delta:arms.map(p=>p.recall.delta),unchangedAssignments:prior(a).length,
    intervening:earlier(a.schedule,cue,event).filter(n=>!before(n[1],a.schedule.bass[cue+1])).length};
}
