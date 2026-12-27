// Compare against the last listening player using the actual site sampler.
import assert from 'node:assert/strict';
import {render} from '../round104/listen.mjs';
await render(async({old,current,study,record,play,save,silence,difference,version,sr})=>{
  const name=key=>'continuonet-r'+version+'-'+key;
  const clips={};
  for(const [id,r] of Object.entries(study.cases)){
    const a=old.takes[id],b=current.takes[id];
    assert.deepEqual(a.config,b.config);
    const end=Math.max(a.take.length,b.take.length)+1.25;
    const prev=await play(a.take,0,end,r.instrument);
    const now=await play(b.take,0,end,r.instrument);
    const start=Math.max(0,r.start-.25),stop=Math.min(end,r.stop+.35);
    const change=difference(prev,now,start,stop);
    record.windows.push({label:r.label,change,start,stop});
    assert.equal(change.rms>.001,r.label!=='control');
    if(r.label==='control'){assert.deepEqual(a.take,b.take);continue}
    await save(name(r.label+'-full'),[now]);
    const clip=(a,x,y)=>a.subarray(4*Math.round(x*sr),4*Math.round(y*sr));
    clips[r.label]=clip(now,start,stop);
    await save(name(r.label),[clip(prev,start,stop),silence(.65),clips[r.label]]);
  }
  await save(name('levels'),['plain','middle','rich','florid'].flatMap((k,i)=>i?[silence(.65),clips[k]]:[clips[k]]));
});
