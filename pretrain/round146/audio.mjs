// Match the installed stereo sampler, including key-off and the room.
import assert from 'node:assert/strict';
import {render} from '../round104/listen.mjs';
await render(async({old,current,study,record,play,save,silence,difference,sr,version})=>{
  const name=key=>'continuonet-r'+version+'-'+key;
  const clips={},levels=['control','sparse','middle','rich','florid'];
  const series=keys=>keys.flatMap((k,i)=>i?[silence(.8),clips[k]]:[clips[k]]);
  function clip(pcm,start,end){
    const buffer=Buffer.from(pcm.subarray(Math.round(start*sr)*4,Math.round(end*sr)*4));
    const n=buffer.length/4;
    for(let i=0;i<n;i++){
      const gain=Math.min(1,i/(sr*.018),(n-i-1)/(sr*.12));
      if(gain<1)for(const c of [0,2]){
        const a=i*4+c;
        buffer.writeInt16LE(Math.round(gain*buffer.readInt16LE(a)),a);
      }
    }
    return buffer;
  }
  for(const [id,r] of Object.entries(study.cases)){
    const a=old.takes[id],b=current.takes[id];
    assert.deepEqual(a.config,b.config);
    const end=Math.max(a.take.length,b.take.length)+1.6;
    const currentPCM=await play(b.take,0,end,r.instrument);
    const prior=await play(a.take,0,end,r.instrument);
    const start=Math.max(0,r.start-.2),stop=r.ending?end:r.stop-.006;
    const change=difference(prior,currentPCM,start,stop);
    const same=levels.includes(r.label)||!!r.ending;
    if(same)assert.deepEqual(a.take,b.take);
    assert.equal(change.rms>.001,!same,r.label);
    const slot={label:r.label,change,start,arrival:r.arrival,stop};
    if(!same){
      assert.deepEqual(a.take.bass,b.take.bass);
      assert.deepEqual(a.take.notes.filter(n=>n[1]<r.start),b.take.notes.filter(n=>n[1]<r.start));
      assert.ok(difference(prior,currentPCM,0,start).rms<.00001);
    }
    const take=clips[r.label]=clip(currentPCM,start,stop);
    await save(name(r.label),[take]);
    if(!same){
      await save(name(r.label+'-pair'),[clip(prior,start,stop),silence(.85),take]);
      await save(name(r.label+'-full'),[currentPCM]);
    }
    if(levels.includes(r.label)){
      const parts={};
      for(const pc of [2,5,9]){
        const notes=b.take.notes.filter(n=>n[0]%12===pc&&n[1]<r.stop);
        parts[pc]=await play({...b.take,notes},0,r.stop+1,r.instrument);
      }
      // Independent stereo renders of each pitch class retain the room and
      // release samples. Measure 100 ms windows, stepping every 25 ms.
      function level(pcm,time){
        const begin=Math.round((time-.05)*sr)*4,end=begin+4410*4;
        let power=0;
        for(let pos=begin;pos<end;pos+=2)power+=pcm.readInt16LE(pos)**2;
        return 10*Math.log10(Math.max(1e-15,power/(2*4410*32768**2)));
      }
      const out={above12:0,weakThird:0,active:0,simultaneous:0,longest:0};
      let run=0;
      for(let j=0;j*.025+.05<r.stop-.05;j++){
        const [d,f,a]=[2,5,9].map(pc=>level(parts[pc],j*.025+.05));
        if(a>-55&&a>d+12){out.above12+=25;run+=25;out.longest=Math.max(run,out.longest)}
        else run=0;
        if(Math.max(d,f,a)<-55)continue;
        out.active+=25;
        if(f<Math.max(d,a)-12)out.weakThird+=25;
        if(f>=Math.max(d,a)-12&&a>=Math.max(d,f)-12)out.simultaneous+=25;
      }
      slot.wetMs=out;
    }
    console.log(r.label,change.rms,slot.wetMs??'');
    record.windows.push(slot);
  }
  await save(name('held'),series(['held-major','held-minor']));
  await save(name('endings'),series(['spread','neighbor','flourish-major','flourish-minor']));
  await save(name('pedals'),series(levels));
});
