// Package verified readings using the site's own saved-take codec. No web application required.
import {readFile,writeFile} from 'node:fs/promises';
import {resolve,basename} from 'node:path';
import {pathToFileURL,fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
const root=fileURLToPath(new URL('../../',import.meta.url));
const site=process.env.CONTINUONET_SITE || resolve(root,'../cbassuarez.github.io');
const lab=resolve(site,'public/labs/continuonet');
const {open}=await import(pathToFileURL(resolve(lab,'address.js')));
const {pack,unpack,body}=await import(pathToFileURL(resolve(lab,'take.js')));
const {parse}=await import(pathToFileURL(resolve(lab,'music.js')));
const dir=resolve(process.argv[2],'..','takes-'+basename(process.argv[2]));
const source=JSON.parse(await readFile(resolve(dir,'source.json')));
const takes={}, writtenOut=[], compare=(a,b)=>{assert.ok(Math.abs(a-b)<.002501);return Math.abs(a-b);};
let worst=0, all=0;
for (const [id,{config:c,take:t}] of Object.entries(source.takes)){
  const explicit=score=>score.split(/\s+/).map(word=>word==='|'||word.includes('*')?word:word+'*1').join(' ');
  const params=new URLSearchParams({k:c.key,m:typeof c.meter==='number'?c.meter+'/4':c.meter,
    n:c.passes??1,s:c.seed,b:explicit(c.text),i:c.instrument??'harpsichord',q:c.bpm,t:c.timing??'auto',
    r:({couperin:'french',diruta:'italian',santamaria:'spanish'})[c.school]??'mixed',c:c.closing??'key'});
  const phrase=parse(explicit(c.text),c.key);
  const ending=c.finish?parse(explicit(c.finish),c.key):[];
  const expanded=[...Array.from({length:t.rounds},()=>phrase).flat(),...ending];
  // The site's saved-take format reserves only the last bass for a separate
  // ending. Write longer conclusions out in full, keeping all played keys.
  const unroll=ending.length>1;
  if(unroll){
    params.set('b',[...Array(t.rounds).fill(explicit(c.text)),explicit(c.finish)].join(' | '));
    params.set('n','1');
    writtenOut.push(id);
  }else if(c.finish)params.set('f',explicit(c.finish));
  if(c.style)params.set('g',c.style);
  if(c.florid===0)params.set('o',0);
  else params.set('e',c.florid??1);
  params.set('p',pack(unroll?{...t,rounds:1}:t));
  const opened=open(params);
  const r=unpack(params.get('p'),opened);
  assert.ok(r,id);
  const count=body(opened);
  const played=[...Array.from({length:r.rounds},()=>opened.notes.slice(0,count)).flat(),...opened.notes.slice(count)];
  assert.deepEqual(played,expanded,id+' score order');
  assert.equal(played.length,t.bass.length,id+' written bass count');
  assert.equal(t.bass.length,r.bass.length);
  assert.equal(t.notes.length,r.notes.length);
  t.bass.forEach((a,i)=>{worst=Math.max(worst,compare(a,r.bass[i]));});
  const ordered=[...t.notes].sort((a,b)=>a[1]-b[1]||a[0]-b[0]);
  r.notes.forEach(([m,on,off,o],i)=>{
    const note=ordered[i];
    assert.equal(note[0],m);assert.equal(note[3],o);
    worst=Math.max(worst,compare(note[1],on),compare(note[2],off));
    all++;
  });
  takes[id]=params.toString();
}
const packed={checkpoint:source.checkpoint,notes:all,maxErrorMs:worst*1000,writtenOut,takes};
await writeFile(resolve(dir,'links.json'),JSON.stringify(packed,null,2)+'\n');
console.log(Object.keys(takes).length,all,worst*1000);
