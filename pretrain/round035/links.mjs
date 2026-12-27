import {readFile,writeFile} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
import {resolve} from 'node:path';
import assert from 'node:assert/strict';
const dir=fileURLToPath(new URL('.',import.meta.url));
const json=async p=>JSON.parse(await readFile(resolve(dir,p)));
const bank=await json('../../local/round035/links.json');
const original=(await json('../round034/receipt.json')).checkpoint;
const origin='http://127.0.0.1:8784';
const lab='/labs/continuonet/';
const info=await (await fetch(origin+lab+'checkpoint.json')).json();
for(const k of ['checkpoint','entry','model','ui','transportBridge'])assert.equal(info[k],original[k]);
assert.equal(bank.checkpoint,info.checkpoint);
for(const [tag,fragment] of Object.entries(bank.takes)){
  const res=await fetch(origin+'/listen/'+tag,{redirect:'manual'});
  assert.equal(res.status,302);
  assert.equal(res.headers.get('location'),lab+'#'+fragment);
}
const routes=Object.keys(bank.takes);
assert.equal(routes.length,151);
await writeFile(resolve(dir,'routes.json'),JSON.stringify({info,count:routes.length,added:routes.filter(k=>k.startsWith('prepare-'))},null,2)+'\n');
console.log(info.checkpoint,routes.length);
