// Compare the actual served configuration functions at every supported ending shape.
import {readFileSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
import {resolve} from 'node:path';
import assert from 'node:assert/strict';
const dir=process.argv[2];
const {parse,forPlayer}=await import(pathToFileURL(resolve(dir,'music.js')));
const {REGIONS,characterOf}=await import(pathToFileURL(resolve(dir,'character.js')));
const [before,plain,debug]=JSON.parse(readFileSync(0)).map(script=>{
  const f=script.slice(script.indexOf('function configuration('));
  return Function('forPlayer','REGIONS','characterOf','return '+f.slice(0,f.indexOf('\n}')+2))(forPlayer,REGIONS,characterOf);
});
const counts={total:0,split:0,unchanged:0,noGenreOverride:0,bare:0,silent:0,light:0};
const tests=[];
for(const passes of [1,2,0])for(const finish of [true,false])
  for(const last of ['C3*3','C3:t.s.*3','C3:unis.*3','C3:s.a.*3','C3:4-3*3'])
  for(const body of ['','C3*3 | F3*3 | G2*3','C3*1 G2*1','C3*1 r*1 G2*1','C3:t.s.*1 F3*1 G2*1','C3*1 D3:(6)*1 G2*1']){
    if(!body&&last!=='C3*3')continue;
    const of={meter:'3/4',key:'C',seed:50115,instrument:'harpsichord',
      notes:parse(body+' '+last,'C'),passes,finish,ornaments:true,set:{region:'mixed',bpm:80,timing:'micro'}};
    const label=characterOf(of).genre;
    const old=before({of}),trial=plain({of});
    assert.deepEqual(debug({of}),trial);
    assert.equal(trial.style,label);
    const changed=passes===1&&finish&&Boolean(body);
    let want={...old,style:label};
    if(changed){
      // The same written bass with a repeat already separates its last note.
      const {text,finish}=before({of:{...of,passes:2}});
      want={...old,style:label,text,finish};
      counts.split++;
      assert.ok(want.finish&&!old.finish);
      assert.deepEqual(old.text.split(/\s+/).filter(w=>w!=='|'),
        [...trial.text.split(/\s+/).filter(w=>w!=='|'),trial.finish]);
      for(const k of ['hands','silent','light'])assert.deepEqual(old[k],trial[k]);
      if(body==='C3*3 | F3*3 | G2*3')tests.push({last,trial});
    }else counts.unchanged++;
    assert.deepEqual(trial,want);
    counts.noGenreOverride++;
    counts.total++;
    if(trial.hands)counts.bare++;
    if(trial.silent.length)counts.silent++;
    if(trial.light)counts.light++;
  }
console.log(JSON.stringify({counts,tests}));
