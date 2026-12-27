// Query the editor as it stands. No copy of its figure logic.
import {writeFile,readFile} from 'node:fs/promises';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {resolve} from 'node:path';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
const dir=fileURLToPath(new URL('.',import.meta.url));
const site=process.env.CONTINUONET_SITE||resolve(dir,'../../../../cbassuarez.github.io');
const path=resolve(site,'public/labs/continuonet/figures.js');
const {realize,keyAlter}=await import(pathToFileURL(path));
const rows=[];
for(let sig=-7;sig<=7;sig++)for(let letter=0;letter<7;letter++)for(const fig of ['#','b','n']){
    const alter=keyAlter(letter,sig);
    const name='CDEFGAB'[letter]+['b','','#'][1+alter]+'3';
    const [result]=realize([{letter,alter,fig}],sig);
    assert.ok(!result.error);
    const third=result[0].notes.find(n=>n.k===3);
    assert.ok(third);
    rows.push([sig,name,fig,result[0].text,third.letter,third.alter]);
}
assert.equal(rows.length,315);
const file=resolve(dir,'../../../local/round073/hand/letters.json');
await writeFile(file,JSON.stringify({source:createHash('sha256').update(await readFile(path)).digest('hex'),rows})+'\n');
console.log(rows.length);
