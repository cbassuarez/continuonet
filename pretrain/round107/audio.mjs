// Include the same bass and complete lead-in through the site's real keyboard.
import assert from 'node:assert/strict';
import {render} from '../round104/listen.mjs';
await render(async({old,current,study,record,play,save,silence,difference,version})=>{
  const suffix=n=>'continuonet-r'+version+'-'+n;
  for (const [id,row]of Object.entries(study.cases)){
    const a=old.takes[id],b=current.takes[id],{instrument,label,at}=row;
    assert.deepEqual(a.config,b.config);
    if(!row.newKeys){
      assert.equal(label,'control');assert.deepEqual(a.take,b.take);
      const p=await play(a.take,0,4,instrument),q=await play(b.take,0,4,instrument);
      const check=difference(p,q);
      assert.ok(check.rms<1e-5);
      record.windows.push({label,check});continue;
    }
    const begin=Math.max(0,at-1.44),end=Math.min(a.take.length,b.take.length,row.last+1.65);
    const first=await play(a.take,begin,end,instrument),now=await play(b.take,begin,end,instrument);
    const mask=b.take.notes.filter(n=>!row.newKeys.some(note=>note.every((v,k)=>v===n[k])));
    assert.equal(mask.length+row.newKeys.length,b.take.notes.length);
    const control=await play({...b.take,notes:mask},begin,end,instrument);
    const before=difference(control,now,0,at-begin-.001),struck=difference(control,now,at-begin,end-begin);
    assert.ok(before.rms<1e-5&&struck.rms>1e-4&&struck.first!=null&&struck.first<at-begin+.1);
    const moved=difference(first,now);
    assert.ok(moved.rms>1e-4);
    const fixed=[];
    for (const note of row.kept){
      assert.ok(note[1]<at&&note[2]>row.last);
      const other=b.take.notes.filter(n=>!note.every((v,k)=>v===n[k]));
      const test=await play({...b.take,notes:other},begin,end,instrument);
      const heard=difference(test,now,at-begin,row.last-begin);
      assert.ok(heard.rms>1e-5);fixed.push(heard);
    }
    await save(suffix(label),[first,silence(.52),now]);
    if(label==='folia')await save(suffix(label+'-whole'),[await play(b.take,0,b.take.length+.85,instrument)]);
    record.windows.push({label,begin,end,moved,before,struck,fixed});
    console.log(label,at,row.last,fixed.length);
  }
});
