// Play the complete hand before cropping, to retain resonating keys across each cut.
import assert from 'node:assert/strict';
import {render} from '../round104/listen.mjs';
await render(async({old,current,study,record,play,save,silence,difference,sr,version})=>{
  const name=s=>'continuonet-r'+version+'-'+s;
  const clips={},cadences=[];
  for(const [id,r] of Object.entries(study.cases)){
    const take=current.takes[id].take;
    const pcm=await play(take,0,take.length+1.25,r.instrument);
    const start=Math.max(0,r.start-.035);
    // End just before the first attack of the following harmony. Its
    // trill belongs to the next phrase. Full takes are never shortened.
    const next=take.bass.find(t=>t>r.stop-.43);
    const end=r.ordinary?take.length+1.25:next-.006;
    assert.ok(start<r.arrival && r.arrival<end);
    if(r.ordinary){
      assert.deepEqual(old.takes[id],current.takes[id]);
      cadences.push(pcm);
    }else{
      assert.ok(r.hand.max_error_s<1.e-8);
    }
    const clip=Buffer.from(pcm.subarray(4*Math.round(start*sr),4*Math.round(end*sr)));
    const frames=clip.length/4;
    for(let i=0;i<frames;i++){
      const gain=Math.min(1,i/(sr*.022),(frames-i-1)/(sr*.108));
      if(gain<1)for(const ch of [0,2]){
        const pos=i*4+ch;
        clip.writeInt16LE(Math.round(gain*clip.readInt16LE(pos)),pos);
      }
    }
    const at=Math.round(r.arrival*sr);
    const strength=difference(Buffer.alloc(pcm.length),pcm,(at-2205)/sr,(at+8820)/sr);
    assert.ok(strength.rms>.0005);
    record.windows.push({label:r.label,start,end,at:r.arrival,contacts:r.witness.filter(n=>n[1]<end).length,rms:strength.rms});
    await save(name(r.label+'-full'),[pcm]);
    await save(name(r.label),[clip]);
    clips[r.label]=clip;
  }
  assert.equal(cadences.length,2);
  await save(name('halves'),[cadences[0],silence(.68),cadences[1]]);
  await save(name('returns'),['division','promise','thin','prepare','evaded'].flatMap(
      (s,i)=>i?[silence(.72),clips[s]]:[clips[s]]));
});
