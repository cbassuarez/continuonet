// Original and new whole performances. Only the agreed key-up times can differ.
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
    const a=old.takes[id],b=current.takes[id],same=v.label==='wave';
    assert.deepEqual(a.config,b.config);
    const parent=a.take,trial=b.take;
    const shorten=new Map();
    const indices=new Set();
    for(const [j,z]of trial.notes.entries()){
      const [p,t,u,k]=parent.notes[j];
      assert.deepEqual([p,t,k],[z[0],z[1],z[3]]);
      if(z[2]===u)continue;
      assert.ok(z[2]>u && v.witness.some(([m,x,y,r])=>p===m&&x===t&&y===z[2]&&r===k));
      shorten.set(j,u);
      if(v.start<=t&&t<v.stop)indices.add(j);
    }
    assert.equal(shorten.size,same?0:v.witness.length);
    assert.equal(indices.size,same?0:v.focus.length);
    const back=(select)=>({...trial,notes:trial.notes.map((row,j)=>select.has(j)?
       [row[0],row[1],shorten.get(j),row[3]]:row)});
    assert.deepEqual(back(shorten),parent);
    const start=Math.max(0,v.start-.55),stop=Math.min(v.seconds,v.stop+.8);
    const time=stop+.35;
    const early=await play(parent,0,time,v.instrument);
    const now=await play(trial,0,time,v.instrument);
    const undo=await play(back(indices),0,time,v.instrument);
    const mix=difference(early,now,v.start,v.stop);
    const focus=difference(undo,now,v.start,v.stop);
    if(same)assert.ok(mix.rms<.00001&&focus.rms<.00001);
    else{
      const release=Math.min(...Array.from(indices,j=>shorten.get(j)));
      assert.ok(focus.rms>.0001&&mix.rms>.0001);
      assert.ok(Math.abs(focus.first-release)<.035);
      assert.ok(difference(undo,now,0,release-.012).rms<.00001);
    }
    const first=excerpt(early,start,stop),next=excerpt(now,start,stop),gap=silence(.78);
    const at=seconds((first.length+gap.length)/4);
    await save(file(v.label),[next]);
    if(!same){
      pairs[v.label]=[first,gap,next];
      await save(file(v.label+'-pair'),pairs[v.label]);
    }
    record.windows.push({label:v.label,start,stop,mix,focus,changed:shorten.size,selected:indices.size,after:same?null:at});
    console.log(v.label,shorten.size,indices.size,focus.relative,at);
  }
  await save(file('lengths'),['dip','chain','octave'].flatMap((n,i)=>i?[silence(1.15),...pairs[n]]:pairs[n]));
});
