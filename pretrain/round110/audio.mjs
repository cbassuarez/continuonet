// Full acoustic lead-in. Compare earlier and later renderings, then isolate the schedule change.
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {resolve} from 'node:path';
import {render} from '../round104/listen.mjs';
await render(async({old,current,study,record,play,save,silence,difference,version,dir,local})=>{
  const json=async(d,n)=>JSON.parse(await readFile(resolve(d,n+'.json')));
  const summary=await json(dir,'before');
  const suffix=n=>'continuonet-r'+version+'-'+n;
  for (const [id,row]of Object.entries(study.cases)){
    const a=old.takes[id],b=current.takes[id],{instrument,label,at}=row;
    assert.deepEqual(a.config,b.config);
    if(label==='control'){
      assert.deepEqual(a.take,b.take);
      const p=await play(a.take,0,4,instrument),q=await play(b.take,0,4,instrument);
      const check=difference(p,q);
      assert.ok(check.rms<1e-5);
      record.windows.push({label,check});continue;
    }
    const early=summary.cases[id],start=Math.min(at,early.at);
    const begin=Math.max(0,start-1.49),end=Math.min(a.take.length,b.take.length,Math.max(row.last,early.last)+1.37);
    const first=await play(a.take,begin,end,instrument),now=await play(b.take,begin,end,instrument);
    const played=difference(first,now,start-begin,Math.min(end,Math.max(row.last,early.last))-begin);
    // Preserve the entire new bass and the previous harmonic context.
    const swapped={...b.take,notes:[...b.take.notes.filter(n=>!row.witness.some(z=>z[0]===n[0]&&z[1]===n[1])),
      ...early.witness.map(([m,x,y,h])=>[m,x+at-early.at,y+at-early.at,h])].sort((u,v)=>u[1]-v[1])};
    const part=await play(swapped,begin,end,instrument);
    const localChange=difference(part,now,at-begin,Math.min(end,row.last)-begin);
    assert.ok(played.rms>.0002&&localChange.rms>.0002,label);
    await save(suffix(label),[first,silence(.52),now]);
    record.windows.push({label,begin,end,played,localChange});
    console.log(label,at,row.last,played.relative,localChange.relative);
  }
  const a=await json(local,'approach-107'),b=await json(local,'approach-110');
  assert.deepEqual(a.config,b.config);
  const start=Math.max(0,Math.min(a.start,b.start)-1.10),end=Math.max(a.end,b.end)+1.4;
  const oldCad=await play(a.take,start,end,'harpsichord'),newCad=await play(b.take,start,end,'harpsichord');
  const heard=difference(oldCad,newCad,Math.min(a.start,b.start)-start,Math.max(a.end,b.end)-start);
  assert.ok(heard.rms>.0002);
  record.native={start,end,heard};
  await save(suffix('approach'),[oldCad,silence(.52),newCad]);
});
