"""Verify only the native replay survivors in the mounted JS scheduler and take codec."""
from pathlib import Path
import json
import subprocess
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from answer167_clock import OUT,ORIGINAL,load,save,panel

CHECK=r"""
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const {modules,control,trial,config:c}=JSON.parse(readFileSync(0,'utf8'));
const cache=new Map();
function load(name){
  if(cache.has(name))return cache.get(name);
  assert.ok(modules[name],name);
  const src=modules[name].replace(/from '\.\/([^']+)'/g,(_,key)=>"from '"+load(key)+"'");
  const url='data:text/javascript;base64,'+Buffer.from(src).toString('base64');
  cache.set(name,url);
  return url;
}
const {open,address}=await import(load('address.js'));
const {body,last,pack,unpack,heard}=await import(load('take.js'));
const {Performance}=await import(load('audio.js'));
const s=modules['script.js'];
const start=s.indexOf('function appendReading(');
assert.ok(start>0);
const append=new Function(s.slice(start,s.indexOf('\n}',start)+2)+'\nreturn appendReading;')();
const params=new URLSearchParams({k:c.key,m:c.meter,b:c.text,q:c.bpm,g:c.style,n:1,s:c.seed,
  e:c.florid,t:c.timing,c:c.closing,i:c.instrument,r:'french'});
const piece=open(params), count=body(piece);
assert.equal(count,c.form.counts.reduce((a,b)=>a+b,0));
const grid=t=>Math.round(200*t)/200;
const player=()=>({notes:[],bass:[],rounds:[],history:null,length:0,now:0,tick(){},add:Performance.prototype.add});
function verify(input){
  const p=player();
  append(p,input,{count,rounds:1,last:true});
  assert.ok(p.closed&&p.rounds.length===1&&p.bass.length===count&&p.notes.length===input.notes.length);
  const encoded=pack(last(heard(p,false),1));
  const a=address(piece);
  a.set('p',encoded);
  const query=new URLSearchParams(a.toString());
  const loaded=open(query);
  assert.deepEqual(loaded.notes,piece.notes);
  assert.equal(loaded.seed,c.seed);
  const r=unpack(query.get('p'),loaded);
  assert.ok(r&&r.rounds===1);
  assert.deepEqual(r.bass,input.bass.map(grid));
  assert.equal(r.length,grid(input.length));
  assert.deepEqual(r.notes,[...input.notes].sort((a,b)=>a[1]-b[1]||a[0]-b[0])
    .map(([m,t,u,k])=>[m,grid(t),grid(u),k]));
  const replay=player();
  replay.add(r,{count,rounds:1,last:true});
  assert.ok(replay.closed);
  assert.deepEqual(replay.notes,r.notes);
  assert.deepEqual(replay.bass.map(x=>x[0]),r.bass);
  return {query:query.toString(),count:r.notes.length,notes:r.notes};
}
const a=verify(control),b=verify(trial);
const diff=(x,y)=>x.notes.filter(n=>!y.notes.some(m=>n.every((v,j)=>v===m[j])));
const removed=diff(a,b),added=diff(b,a);
assert.equal(added.length,2*removed.length);
assert.ok(removed.length>0);
for(const [m,a,b,k] of removed){
  const matches=added.filter(x=>x[0]===m&&x[3]===k);
  assert.equal(matches.length,2);
  assert.ok(matches[0][1]===a&&matches[1][2]===b&&matches[0][2]<matches[1][1]);
}
process.stdout.write(JSON.stringify({removed,added,control:a.query,trial:b.query,contacts:[a.count,b.count]}));
"""


def main():
    _,_,raw,meta=panel.port.build('167')
    assert meta['checkpoint']==panel.PIN and meta['files']['bridge.py']==load(ORIGINAL/'plan.json')['meta']['files']['bridge.py']
    for row in load(OUT/'summary.json')['rows']:
        if row['status']!='clean' or not row.get('nativeReplay'):continue
        label=f"{row['name']}-{row['seed']}"
        pair=load(OUT/(label+'.json'))
        pair['modules']={k:raw[k].decode() for k in ('script.js','audio.js','take.js','address.js','character.js','music.js','figures.js')}
        result=subprocess.run(['node','--input-type=module','--eval',CHECK],input=json.dumps(pair),
                capture_output=True,text=True,cwd=panel.port.ROOT)
        if result.returncode:raise ValueError(result.stderr[-1000:])
        saved=json.loads(result.stdout)
        save(label+'-saved.json',saved)
        print(label,saved['contacts'],saved['removed'],saved['added'])


if __name__=='__main__':
    main()
