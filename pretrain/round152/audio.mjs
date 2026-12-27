// Compare identical approaches and include the following chord.
import {render} from '../round104/listen.mjs';
import assert from 'node:assert/strict';
await render(async({old,current,study,record,play,save,silence,difference,sr,version})=>{
  const {readFile}=await import('node:fs/promises');
  const previous=JSON.parse(await readFile(new URL('./before.json',import.meta.url))).cases;
  const name=key=>'continuonet-r'+version+'-'+key;
  const clips=[],answers=[];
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
    const end=t.end+1.;
    const parent=await play(a.take,0,end,t.instrument);
    const currentPCM=await play(b.take,0,end,t.instrument);
    const start=t.start-.30,stop=t.end-.02;
    const earlier=difference(parent,currentPCM,0,t.arrival+.25);
    const change=difference(parent,currentPCM,t.arrival,t.stop);
    assert.ok(earlier.rms<.00001&&change.rms>.001);
    // Same room, key release samples and envelope; upper hands only.
    const levels=[];
    for(const [{take},item]of [[a,previous[id]],[b,t]]){
      const rh={...take,notes:item.right.map(j=>take.notes[j])};
      const alone=await play(rh,0,end,t.instrument);
      const db=[];
      for(let j=0;j*.025+.1<t.stop-t.arrival;j++){
        let at=Math.round(sr*(t.arrival+j*.025))*4,pwr=0;
        for(let i=at;i<at+4410*4;i+=2)pwr+=alone.readInt16LE(i)**2;
        db.push(10*Math.log10(Math.max(1e-15,pwr/(2*4410*32768**2))));
      }
      db.sort((x,y)=>x-y);
      assert.ok(db.at(-1)>-50);
      levels.push({p10:db[Math.floor(.1*db.length)],p50:db[Math.floor(.5*db.length)],
                   under50ms:25*db.filter(x=>x< -50).length});
    }
    const before=excerpt(parent,start,stop),after=excerpt(currentPCM,start,stop);
    if(clips.length)clips.push(silence(.82));
    clips.push(after);
    if(t.label.startsWith('answer')){
      if(answers.length)answers.push(silence(.82));
      answers.push(after);
    }
    await save(name(t.label+'-pair'),[before,silence(.8),after]);
    await save(name(t.label),[after]);
    record.windows.push({label:t.label,start,stop,change,earlier,arrival:t.arrival,
                         after:stop-start+.8,levels});
    console.log(id,change.rms,earlier.rms,levels.map(x=>x.p10));
  }
  await save(name('sequence'),clips);
  await save(name('answers'),answers);
});
