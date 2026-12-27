// Renders use exactly the scheduler's notes. Also check the specific moving voice in isolation.
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {resolve} from 'node:path';
import {render} from '../round104/listen.mjs';
await render(async({old,current,study,record,play,save,silence,difference,version,dir})=>{
  const summary=JSON.parse(await readFile(resolve(dir,'before.json')));
  const suffix=n=>'continuonet-r'+version+'-'+n;
  for(const [id,row]of Object.entries(study.cases)){
    const a=old.takes[id],b=current.takes[id],{instrument,label}=row,prior=summary.cases[id];
    assert.deepEqual(a.config,b.config);
    if(label==='control'){
      assert.deepEqual(a.take,b.take);
      const before=await play(a.take,0,5,instrument),now=await play(b.take,0,5,instrument);
      const check=difference(before,now);
      assert.ok(check.rms<1e-5);
      record.windows.push({label,check});continue;
    }
    assert.equal(prior.grips,row.grips);
    const begin=Math.max(0,Math.min(row.start,prior.start)-1.78);
    const end=Math.min(Math.max(a.take.length,b.take.length)+.6,Math.max(row.end,prior.end)+2.51);
    const before=await play(a.take,begin,end,instrument),now=await play(b.take,begin,end,instrument);
    const played=difference(before,now,row.start-begin,row.end-begin);
    const omit=new Set(row.passage);
    const only={...b.take,notes:b.take.notes.filter((n,i)=>omit.has(i))};
    const out={...b.take,notes:b.take.notes.filter((n,i)=>!omit.has(i))};
    assert.equal(only.notes.length,row.witness.length);
    const bare=await play(out,begin,end,instrument);
    const exposed=await play(only,begin,end,instrument);
    const removed=difference(bare,now,row.start-begin,row.end-begin);
    assert.ok(played.rms>.0002&&removed.rms>.0002);
    await save(suffix(label),[before,silence(.6),now]);
    await save(suffix(label+'-voice'),[exposed,silence(.6),now]);
    await save(suffix(label+'-full'),[await play(b.take,0,b.take.length+1.2,instrument)]);
    record.windows.push({label,begin,end,played,removed,keys:omit.size});
    console.log(label,row.start,row.end,played.relative,removed.relative);
  }
});
