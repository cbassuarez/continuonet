// Inspect changes to the audible lower hand with the same gain, sampler and sounding lead-in.
import {render} from './listen.mjs';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {resolve} from 'node:path';

await render(async({old,current,study,record,play,save,silence,difference,version,dir})=>{
  const before=JSON.parse(await readFile(resolve(dir,'before.json')));
  const chain=[];
  for(const [id,r]of Object.entries(study.cases)){
    const {label:name,instrument,at}=r;
    const a=old.takes[id].take,b=current.takes[id].take;
    assert.deepEqual(a.bass,b.bass);
    assert.equal(a.length,b.length);
    assert.deepEqual(old.takes[id].config,current.takes[id].config);
    const plain=!r.witness,previous=before.cases[id];
    assert.equal(previous.sha256,plain?r.sha256:r.source);
    assert.equal(b.notes.length-a.notes.length,plain?0:2);
    const start=Math.max(0,at-1.5),end=Math.min(a.length+.6,at+2.1);
    const x=await play(a,start,end,instrument),y=await play(b,start,end,instrument);
    const early=difference(x,y,0,at-start+.012);
    const exposed=difference(x,y,at-start,at-start+.59);
    const whole=difference(x,y);
    assert.ok(early.rms<1e-5);
    const audible=[];
    if(plain)assert.ok(whole.rms<1e-5);
    else{
      assert.ok(exposed.rms>1e-4&&exposed.first!==null,name);
      assert.ok(exposed.first<r.witness[2][1]-start,name);
      // Hold the whole simultaneous accompaniment constant. Check each of
      // the two added contacts independently against its own muted render.
      for(const ref of r.witness.slice(1)){
        const notes=b.notes.filter(n=>!n.every((v,j)=>v===ref[j]));
        assert.equal(notes.length,b.notes.length-1);
        const mask=await play({...b,notes},start,end,instrument);
        const delta=difference(mask,y,ref[1]-start,ref[1]-start+.16);
        assert.ok(delta.rms>1e-4&&delta.first!==null&&delta.first>=ref[1]-start-.001,name);
        audible.push(delta);
      }
      await save('continuonet-r'+version+'-'+name,[x,silence(.5),y]);
      if(['folia','italian','antico'].includes(name))
        chain.push(x,silence(.5),y,silence(.75));
    }
    record.windows.push({name,instrument,start,end,at,plain,early,exposed,whole,audible});
    console.log(name,whole.first,exposed.relative);
  }
  await save('continuonet-r'+version+'-bass',chain.slice(0,-1));
});
