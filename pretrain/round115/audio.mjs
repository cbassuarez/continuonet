// Use the existing site instrument and compare the same bass with the same seed.
import assert from 'node:assert/strict';
import {render} from '../round104/listen.mjs';
await render(async({old,current,study,record,play,save,silence,difference,version})=>{
  const suffix=n=>'continuonet-r'+version+'-'+n;
  for(const [id,row] of Object.entries(study.cases)){
    const a=old.takes[id],b=current.takes[id],{instrument,label}=row;
    assert.deepEqual(a.config,b.config);
    const end=Math.max(a.take.length,b.take.length)+1;
    const before=await play(a.take,0,end,instrument),now=await play(b.take,0,end,instrument);
    const change=difference(before,now);
    const shifts=b.take.bass.map((t,i)=>Math.round(1000*(t-a.take.bass[i])));
    if(label==='control'){
      assert.deepEqual(a.take,b.take);
      assert.ok(change.rms<1e-5);
    }else{
      assert.ok(change.rms>.0002);
      assert.ok(!shifts[0]&&Math.abs(shifts[1])>20);
      await save(suffix(label),[before,silence(.5),now]);
      await save(suffix(label+'-full'),[now]);
    }
    record.windows.push({label,shifts,change});
    console.log(label,shifts,change.rms);
  }
});
