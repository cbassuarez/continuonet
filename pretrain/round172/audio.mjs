// Use the site keyboard and full acoustic lead-in for both sides of each trial.
import {render} from '../round104/listen.mjs';
import assert from 'node:assert/strict';
await render(async({old,current,study,record,play,save,silence,difference,version,sr,seconds})=>{
  const file=x=>'continuonet-r'+version+'-'+x;
  function excerpt(raw,s,e){
    const out=Buffer.from(raw.subarray(Math.round(sr*s)*4,Math.round(sr*e)*4));
    const n=out.length/4;
    for(let j=0;j<n;j++){
      const g=Math.min(1,j/(sr*.018),(n-j-1)/(sr*.095));
      if(g<1)for(const off of [4*j,4*j+2])out.writeInt16LE(Math.round(g*out.readInt16LE(off)),off);
    }
    return out;
  }
  const pairs={};
  for(const [id,v]of Object.entries(study.cases)){
    const a=old.takes[id],b=current.takes[id],label=v.label;
    const start=Math.max(0,v.start-(label==='held'?2.54:1.48)), stop=v.stop+.98;
    // Render from the first bass. Crop only after releasing the keys into the same acoustic.
    const trial=b.take;
    const now=await play(trial,0,stop+.2,v.instrument);
    const next=excerpt(now,start,stop);
    await save(file(label),[next]);
    if(label==='held'){
      assert.equal(a,undefined);
      record.windows.push({label,start,stop,after:null,reason:'earlier refusal'});
      continue;
    }
    const same=label==='sixth';
    assert.deepEqual(a.config,b.config);
    const parent=a.take;
    if(label!=='fifth'){
      assert.deepEqual(parent.bass,trial.bass);
      assert.equal(parent.notes.length,trial.notes.length);
      const outside=take=>take.notes.filter(([,t])=>t<v.start-1e-8||t>=v.stop-1e-8);
      assert.deepEqual(outside(parent),outside(trial));
    }
    const early=await play(parent,0,stop+.2,v.instrument);
    const first=excerpt(early,start,stop),gap=silence(.78);
    const at=seconds((first.length+gap.length)/4);
    const mix=difference(early,now,v.start,v.stop);
    if(same){
      assert.deepEqual(parent,trial);
      assert.ok(mix.rms<.00001);
    }else{
      assert.ok(mix.rms>.0001);
      if(label!=='fifth'&&v.start>.1)assert.ok(difference(early,now,0,v.start-.01).rms<.00001);
      pairs[label]=[first,gap,next];
      await save(file(label+'-pair'),pairs[label]);
    }
    record.windows.push({label,start,stop,mix,after:same?null:at,
        bassUnchanged:JSON.stringify(parent.bass)===JSON.stringify(trial.bass),
        counts:[parent.notes.length,trial.notes.length]});
    console.log(label,mix.relative,at);
  }
  await save(file('turns'),['ornament','lower','quiet'].flatMap((n,i)=>i?[silence(1),...pairs[n]]:pairs[n]));
});
