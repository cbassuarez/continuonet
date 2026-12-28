// Use the site keyboard and full acoustic lead-in for both sides of each reversal.
import {render} from '../round104/listen.mjs';
import assert from 'node:assert/strict';
await render(async({old,current,study,record,play,save,silence,difference,version,sr,seconds})=>{
  const file=x=>'continuonet-r'+version+'-'+x;
  function excerpt(raw,s,e){
    const out=Buffer.from(raw.subarray(Math.round(sr*s)*4,Math.round(sr*e)*4));
    const n=out.length/4;
    for(let j=0;j<n;j++){
      const g=Math.min(1,j/(sr*.018),(n-j-1)/(sr*.095));
      if(g<1)for(const off of [4*j,4*j+2])out.writeInt16LE(Math.round(g*out.readInt16LE(off)),off);
    }
    return out;
  }
  const pairs={};
  for(const [id,v]of Object.entries(study.cases)){
    const a=old.takes[id],b=current.takes[id],same=v.label==='hold';
    assert.deepEqual(a.config,b.config);
    const parent=a.take,trial=b.take;
    const outside=take=>take.notes.filter(([,t])=>!v.windows.some(w=>t>=w.start-1e-8&&t<=w.stop+1e-8));
    assert.deepEqual(outside(parent),outside(trial));
    assert.equal(parent.notes.length,trial.notes.length);
    const changed=v.windows.map(w=>{
      const inSpan=x=>x.notes.filter(([,t])=>t>=w.start-1e-8&&t<=w.stop+1e-8);
      const early=inSpan(parent),now=inSpan(trial);
      assert.equal(early.length,w.count);
      assert.equal(now.length,w.count);
      assert.equal(new Set(early.map(row=>row[1])).size,w.count);
      assert.equal(new Set(now.map(row=>row[1])).size,w.form==='gather'?7:w.count);
      if(same)assert.deepEqual(early,now);
      else assert.notDeepEqual(early,now);
      return {...w,early,now};
    });
    const start=Math.max(0,v.start-1.12),stop=Math.min(v.seconds,v.stop+1.36);
    const time=changed.at(-1).stop+1.87;
    const early=await play(parent,0,time,v.instrument);
    const now=await play(trial,0,time,v.instrument);
    const first=excerpt(early,start,stop),next=excerpt(now,start,stop),gap=silence(.78);
    const at=seconds((first.length+gap.length)/4);
    for(const w of changed){
      w.mix=difference(early,now,w.start,w.stop+.33);
      if(same)assert.ok(w.mix.rms<.00001);
      else{
        assert.ok(w.mix.rms>.0001);
        assert.ok(w.mix.first>=w.start-.005&&w.mix.first<=w.stop);
      }
    }
    const previous=difference(early,now,0,changed[0].start-.01);
    assert.ok(previous.rms<.00001);
    await save(file(v.label),[next]);
    if(!same){
      pairs[v.label]=[first,gap,next];
      await save(file(v.label+'-pair'),pairs[v.label]);
      if(changed.length>1)await save(file(v.label+'-phrase'),[excerpt(now,0,time-.1)]);
    }
    record.windows.push({label:v.label,start,stop,previous,changed,after:same?null:at});
    console.log(v.label,changed.map(w=>w.mix.relative),at);
  }
  await save(file('strokes'),['turn','gather','return'].flatMap((n,i)=>i?[silence(1),...pairs[n]]:pairs[n]));
});
