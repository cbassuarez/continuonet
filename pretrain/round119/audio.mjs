// Same-instrument matched readings, with no click or change in recording level.
import assert from 'node:assert/strict';
import {render} from '../round104/listen.mjs';
await render(async({old,current,study,record,play,save,silence,difference,version})=>{
  const name=k=>'continuonet-r'+version+'-'+k;
  const examples={};
  for(const [key,r] of Object.entries(study.cases)){
    const a=old.takes[key],b=current.takes[key];
    assert.deepEqual(a.config,b.config);
    const end=Math.max(a.take.length,b.take.length)+1.15;
    const prev=await play(a.take,0,end,r.instrument),next=await play(b.take,0,end,r.instrument);
    const change=difference(prev,next);
    record.windows.push({label:r.label,change});
    const control=r.label==='control';
    assert.equal(change.rms>.0001,!control);
    if(control){assert.deepEqual(a.take,b.take);continue}
    examples[r.label]=b;
    console.log(r.label,change.first,change.rms);
    await save(name(r.label+'-full'),[next]);
    if(r.label.endsWith('sway'))await save(name(r.label),[prev,silence(.65),next]);
  }
  for(const key of ['g','d']){
    const a=examples[key+'-group'],b=examples[key+'-line'];
    assert.deepEqual({...a.config,style:null},{...b.config,style:null});
    const end=Math.max(a.take.length,b.take.length)+1.15;
    const x=await play(a.take,0,end,a.config.instrument),y=await play(b.take,0,end,b.config.instrument);
    const change=difference(x,y);
    assert.ok(change.rms>.001);
    console.log(key,change.first,change.rms);
    record.windows.push({label:key,change});
    await save(name(key),[x,silence(.65),y]);
  }
});
