// Shared browser sampler, with the right-hand take rendered separately.
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {resolve} from 'node:path';
import {render} from '../round104/listen.mjs';
await render(async({old,current,study,record,play,save,silence,difference,version,sr,dir})=>{
  const prior=JSON.parse(await readFile(resolve(dir,'before.json')));
  const name=n=>'continuonet-r'+version+'-'+n;
  function rms(wav,a,b) {
    let sum=0,count=0;
    for(let i=Math.floor(sr*a)*4;i<Math.floor(sr*b)*4;i+=2){
      const x=wav.readInt16LE(i)/32768;sum+=x*x;count++;
    }
    return Math.sqrt(sum/count);
  }
  for(const [id,row]of Object.entries(study.cases)){
    const a=old.takes[id],b=current.takes[id],{instrument,label}=row,control=prior.cases[id];
    assert.deepEqual(a.config,b.config);
    const end=Math.max(row.pedal,control.pedal)+1.55;
    const left=await play(a.take,0,end,instrument),right=await play(b.take,0,end,instrument);
    const delta=difference(left,right,0,row.pedal);
    if(label==='quick'){
      assert.deepEqual(a.take,b.take);
      assert.ok(delta.rms<1e-5);
      record.windows.push({label,delta});continue;
    }
    const isolate=(t,r)=>({...t,notes:r.upper.map(i=>t.notes[i])});
    const before=await play(isolate(a.take,control),0,end,instrument);
    const now=await play(isolate(b.take,row),0,end,instrument);
    const retakes=row.renewed.map(j=>{
      const [m,t]=b.take.notes[j];return {m,t,rms:rms(now,t,t+.18)};
    });
    assert.ok(retakes.length>=2&&retakes.every(x=>x.rms>.002));
    const x=11,y=Math.min(row.pedal,control.pedal)-.6;
    const tail=[before,now].map(w=>rms(w,x,y));
    const stop=Math.min(y,...control.upper.map(i=>a.take.notes[i][2]));
    const held=stop>x?[before,now].map(w=>rms(w,x,stop)):null;
    console.log(label,'prior to release',stop,held,'through the tail',tail);
    if(label==='pedal')assert.ok(stop>20&&held[0]<.00001&&held[1]>.002);
    assert.ok(delta.rms>.001);
    record.windows.push({label,delta,tail,priorToLift:held,stop,interval:[x,y],retakes});
    console.log(label,tail,delta.rms);
    await save(name(label),[left,silence(.6),right]);
    await save(name(label+'-full'),[right]);
    await save(name(label+'-upper'),[before,silence(.6),now]);
  }
});
