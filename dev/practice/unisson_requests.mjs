// Regenerate the exact written exercises, without the bridge's figure expansion.
// Example: node dev/practice/unisson_requests.mjs listen-new
import {mkdir, readFile, writeFile} from 'node:fs/promises';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
import {PRESETS} from './presets.js';

const location=process.argv[2]??'listen-written';
assert.match(location,/^listen-[A-Za-z0-9_-]+$/);
const root=fileURLToPath(new URL('../../local/instrument_practice/unisson/',import.meta.url));
const cases=[];
function add(name,start,duration,seed,key,meter,bass,genre,bpm,timing,level) {
  const hash=new URLSearchParams({k:key,m:meter,n:1,s:seed,b:bass,i:'viol',
    g:genre,r:'french',q:bpm,c:'key',t:timing,e:level});
  cases.push({name,url:'/labs/continuonet/?seed='+seed+'#'+hash,start,duration});
}
add('treble',4,8.5,72241,'D','4/4','D3*2 G3*2 | A3:4-3*4 | D4*4','air',72,'micro',.75);
for(const [name,start,bpm,level] of [['Canarie',41.5,123,.5],['Loure',72,75,1]]) {
  const p=PRESETS.Dances.find(p=>p.name===name);
  assert.equal(p.form.order.join(''),'AABB');
  assert.equal(p.r,'french');
  add(name.toLowerCase(),start,8.2,71102,p.k,p.m,p.b,p.g,bpm,'auto',level);
}
const dir=resolve(root,location),file=resolve(dir,'requests.json');
await mkdir(dir,{recursive:true});
try {
  await writeFile(file,JSON.stringify(cases,null,2)+'\n',{flag:'wx'});
} catch(e) {
  if(e.code!=='EEXIST') throw e;
  const canonical=({url,...rest})=>{
    const [path,hash]=url.split('#');
    return {...rest,path,params:[...new URLSearchParams(hash)]};
  };
  assert.deepEqual(JSON.parse(await readFile(file)).map(canonical),cases.map(canonical));
}
console.log('Verified',file);
