// Check all earlier addresses and eleven extra performances against the same archive.
import {readFile,writeFile} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
import {resolve} from 'node:path';
import assert from 'node:assert/strict';
const dir=fileURLToPath(new URL('.',import.meta.url));
const json=async path=>JSON.parse(await readFile(resolve(dir,path)));
const old=await json('../round036/receipt.json');
const origin='http://127.0.0.1:'+Number(process.argv[2]??8786);
const lab='/labs/continuonet/';
const info=await (await fetch(origin+lab+'checkpoint.json')).json();
assert.deepEqual(info,old.checkpoint);
const bank=await json('../../local/round037/links.json');
assert.equal(bank.checkpoint,info.checkpoint);
for(const [tag,fragment] of Object.entries(bank.takes)){
  const res=await fetch(origin+'/listen/'+tag,{redirect:'manual'});
  assert.equal(res.status,302);
  assert.equal(res.headers.get('location'),lab+'#'+fragment);
}
const count=Object.keys(bank.takes).length;
assert.equal(count,162);
await writeFile(resolve(dir,'routes.json'),JSON.stringify({info,count},null,2)+'\n');
console.log(info.checkpoint,count);
