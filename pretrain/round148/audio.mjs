// Both readings keep the same held G into the fifth. Begin with the full hand.
import {render} from '../round104/listen.mjs';
import assert from 'node:assert/strict';
await render(async({old,current,study,record,play,save,silence,difference,sr,version})=>{
  const name=key=>'continuonet-r'+version+'-'+key;
  const clips=[];
  function excerpt(raw,start,end){
    const buf=Buffer.from(raw.subarray(Math.round(sr*start)*4,Math.round(sr*end)*4));
    const n=buf.length/4;
    for(let i=0;i<n;i++){
      const g=Math.min(1,i/(sr*.028),(n-1-i)/(sr*.09));
      if(g<1)for(const offset of [i*4,i*4+2])buf.writeInt16LE(Math.round(g*buf.readInt16LE(offset)),offset);
    }
    return buf;
  }
  for(const [id,t]of Object.entries(study.cases)){
    const a=old.takes[id],b=current.takes[id];
    assert.deepEqual(a.config,b.config);
    assert.deepEqual(a.take.bass,b.take.bass);
    const attacks=x=>x.take.notes.filter(n=>n[1]>=t.arrival&&n[1]<t.stop).map(n=>n[1]).sort((l,r)=>l-r);
    assert.deepEqual(attacks(a),attacks(b));
    const end=Math.max(a.take.length,b.take.length)+1.55;
    const parent=await play(a.take,0,end,t.instrument);
    const currentPCM=await play(b.take,0,end,t.instrument);
    const start=t.arrival-.9,stop=t.stop-.005;
    const earlier=difference(parent,currentPCM,0,t.returns[0]-.25);
    const change=difference(parent,currentPCM,start,stop);
    assert.ok(earlier.rms<.00001&&change.rms>.001);
    const before=excerpt(parent,start,stop),after=excerpt(currentPCM,start,stop);
    const full=excerpt(currentPCM,t.start-.18,stop);
    if(clips.length)clips.push(silence(.82));
    clips.push(full);
    await save(name(t.label+'-pair'),[before,silence(.8),after]);
    await save(name(t.label),[full]);
    record.windows.push({label:t.label,start,stop,change,earlier,arrival:t.arrival,
                         returns:t.returns.map(s=>s-t.arrival)});
    console.log(id,change.rms,earlier.rms);
  }
  await save(name('held'),clips);
});
