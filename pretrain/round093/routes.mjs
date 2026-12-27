// All historical fragments must survive the new reader.
import {readFile,writeFile} from 'node:fs/promises';
import {context} from './context.mjs';
import {resolve} from 'node:path';
import assert from 'node:assert/strict';
const {dir,previous,local,version}=context(process.argv[3]);
const json=async path=>JSON.parse(await readFile(resolve(dir,path)));
const old=await json('../round'+previous+'/routes.json');
const origin='http://127.0.0.1:'+Number(process.argv[2]??8824);
const lab='/labs/continuonet/';
const info=await (await fetch(origin+lab+'checkpoint.json')).json();
const worker=await json('sound.json');
const bank=await json('../../local/round'+version+'/links.json');
assert.equal(worker.session,info.session);
assert.equal(worker.checkpoint,info.checkpoint);
assert.equal(bank.checkpoint,info.checkpoint);
assert.notEqual(info.checkpoint,old.info.checkpoint);
for(const k of ['entry','ui','bridge','transportBridge','wholeScoreLimit']){
  assert.ok(k in info);
  // R104 moved the existing florid request straight into the shared reader.
  const expected=k==='transportBridge'&&version==='104'?(await json('audit.json')).transport:old.info[k];
  assert.deepEqual(info[k],expected);
}
const prior=await json('../../local/round'+previous+'/links.json');
assert.equal(Object.keys(prior.takes).length,old.count);
for(const [tag,fragment] of Object.entries(prior.takes))assert.equal(bank.takes[tag],fragment,tag);
for(const [tag,fragment] of Object.entries(bank.takes)){
  const res=await fetch(origin+'/listen/'+tag,{redirect:'manual'});
  assert.equal(res.status,302);
  assert.equal(res.headers.get('location'),lab+'#'+fragment);
}
const count=Object.keys(bank.takes).length;
const takes=await json('takes.json');
assert.equal(count,old.count+Object.keys(takes.cases).length-takes.matched.length);
await writeFile(resolve(dir,'routes.json'),JSON.stringify({info,count,prior:old.info.checkpoint},null,2)+'\n');
console.log(info.checkpoint,count);
