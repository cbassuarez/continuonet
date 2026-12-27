// Measure what the heard attack contributes in the same harpsichord and room.
import {render} from '../round104/listen.mjs';
import assert from 'node:assert/strict';
await render(async({old,current,study,record,play,save,silence,difference,sr,version})=>{
  const {readFile}=await import('node:fs/promises');
  const prior=JSON.parse(await readFile(new URL('./before.json',import.meta.url))).cases;
  const name=key=>'continuonet-r'+version+'-'+key;
  const shapes=[];
  function excerpt(raw,start,end){
    const data=Buffer.from(raw.subarray(Math.round(sr*start)*4,Math.round(sr*end)*4));
    const n=data.length/4;
    for(let j=0;j<n;j++){
      const g=Math.min(1,j/(sr*.024),(n-j-1)/(sr*.110));
      if(g<1)for(const off of [4*j,4*j+2])data.writeInt16LE(Math.round(g*data.readInt16LE(off)),off);
    }
    return data;
  }
  function level(pcm,start,end){
    let e=0,peak=0,c=0;
    for(let j=Math.round(sr*start)*4;j<Math.round(sr*end)*4;j+=2){
      const v=pcm.readInt16LE(j)/32768;
      e+=v*v;peak=Math.max(peak,Math.abs(v));c++;
    }
    return {db:10*Math.log10(e/c),peak};
  }
  for(const [id,t] of Object.entries(study.cases)){
    const a=old.takes[id],b=current.takes[id],base=prior[id];
    const control=t.label==='wave';
    assert.deepEqual(a.config,b.config);
    assert.deepEqual(a.take.bass,b.take.bass);
    const start=Math.max(0,t.start-.65);
    const stop=Math.min(t.seconds,t.stop+(t.label==='bridge'?3.4:1.35));
    const end=stop+.5;
    const parent=await play(a.take,0,end,t.instrument),now=await play(b.take,0,end,t.instrument);
    const change=difference(parent,now,t.start,t.stop);
    // Isolate exactly those upper keys whose pitch changes. The control
    // isolates the nine strikes belonging to a pre-existing three-stroke brush.
    const removed=[],levels=[];
    for(const [{take},mark,raw]of [[a,base,parent],[b,t,now]]){
      const witness=new Set(mark.witness.map(x=>JSON.stringify(x)));
      const short=take.notes.filter(x=>!witness.has(JSON.stringify(x)));
      assert.equal(short.length+witness.size,take.notes.length);
      const quieter=await play({...take,notes:short},0,end,t.instrument);
      const missing=difference(raw,quieter,t.start,t.stop);
      assert.ok(missing.rms>.0004,id+' missing heard movement');
      removed.push(missing);
      levels.push(level(raw,t.start,t.stop));
    }
    let repeat=null;
    if(control){
      assert.deepEqual(a.take,b.take);
      const again=await play(a.take,0,end,t.instrument);
      function recheck(x,y){
        let peak=0,count=0;
        for(let i=0;i<x.length;i+=2){
          const d=Math.abs(x.readInt16LE(i)-y.readInt16LE(i));
          if(d)count++;
          peak=Math.max(peak,d);
        }
        const z=difference(x,y);
        // Independent Web Audio convolutions can round to neighboring
        // 16-bit samples. Further than one code step fails this check.
        assert.ok(peak<=1&&z.rms<1e-5,JSON.stringify({peak,count,z}));
        return {count,peak,...z};
      }
      repeat=[recheck(parent,now),recheck(parent,again),recheck(now,again)];
    }
    else assert.ok(change.rms>.0005,id+' negligible sound change');
    const before=excerpt(parent,start,stop),after=excerpt(now,start,stop);
    if(['circle','fan','arc','wave'].includes(t.label)){
      if(shapes.length)shapes.push(silence(.74));
      shapes.push(after);
    }
    if(!control)await save(name(t.label+'-pair'),[before,silence(.8),after]);
    await save(name(t.label),[after]);
    record.windows.push({label:t.label,start,stop,change,after:control?null:stop-start+.8,repeat,removed,levels});
    console.log(id,change.rms,removed.map(x=>x.rms),levels.map(x=>x.db));
  }
  await save(name('four-motions'),shapes);
});
