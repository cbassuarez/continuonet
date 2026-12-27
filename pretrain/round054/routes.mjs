// All historical fragments must survive the new reader.
import {readFile,writeFile} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
import {resolve} from 'node:path';
import assert from 'node:assert/strict';
const dir=fileURLToPath(new URL('.',import.meta.url));
const json=async path=>JSON.parse(await readFile(resolve(dir,path)));
const old=await json('../round053/routes.json');
const origin='http://127.0.0.1:'+Number(process.argv[2]??8803);
const lab='/labs/continuonet/';
const info=await (await fetch(origin+lab+'checkpoint.json')).json();
const worker=await json('worker.json');
const bank=await json('../../local/round054/links.json');
assert.equal(worker.session,info.session);
assert.equal(worker.checkpoint,info.checkpoint);
assert.equal(bank.checkpoint,info.checkpoint);
assert.notEqual(info.checkpoint,old.info.checkpoint);
for(const k of ['entry','ui','bridge','transportBridge','wholeScoreLimit']){
  assert.ok(k in info);
  assert.deepEqual(info[k],old.info[k]);
}
const prior=await json('../../local/round053/links.json');
assert.equal(Object.keys(prior.takes).length,298);
for(const [tag,fragment] of Object.entries(prior.takes))assert.equal(bank.takes[tag],fragment,tag);
for(const [tag,fragment] of Object.entries(bank.takes)){
  const res=await fetch(origin+'/listen/'+tag,{redirect:'manual'});
  assert.equal(res.status,302);
  assert.equal(res.headers.get('location'),lab+'#'+fragment);
}
const count=Object.keys(bank.takes).length;
assert.equal(count,298+Object.keys((await json('takes.json')).cases).length);
await writeFile(resolve(dir,'routes.json'),JSON.stringify({info,count,prior:old.info.checkpoint},null,2)+'\n');
console.log(info.checkpoint,count);
