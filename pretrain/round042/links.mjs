// Keep the old addresses exactly, with a separate four-pair study for physical regression checks.
import {readFile, writeFile} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
import {resolve, basename} from 'node:path';
import assert from 'node:assert/strict';
const dir=fileURLToPath(new URL('.',import.meta.url));
const json=async path=>JSON.parse(await readFile(resolve(dir,path)));
const older=await json('../../local/round041/links.json');
const bank=await json('../../local/round042/takes-'+basename(process.argv[2])+'/links.json');
const report=await json('takes.json');
assert.equal(bank.checkpoint,report.checkpoint);
assert.equal(older.checkpoint,(await json('../round041/receipt.json')).checkpoint.checkpoint);
assert.equal(Object.keys(older.takes).length,202);
assert.equal(Object.keys(bank.takes).length,Object.keys(report.cases).length);
assert.deepEqual(Object.keys(bank.takes),Object.keys(report.cases));
const book={checkpoint:bank.checkpoint,notes:bank.notes+older.notes,
            maxErrorMs:Math.max(bank.maxErrorMs,older.maxErrorMs),writtenOut:[...older.writtenOut,...bank.writtenOut],
            takes:{...older.takes,...bank.takes}};
assert.equal(Object.keys(book.takes).length,202+Object.keys(bank.takes).length);
assert.ok(book.maxErrorMs<=2.500001);
report.fragments=bank.takes;
await writeFile(resolve(dir,'takes.json'),JSON.stringify(report,null,1)+'\n');
await writeFile(resolve(dir,'../../local/round042/links.json'),JSON.stringify(book,null,1)+'\n');
console.log(book.checkpoint,book.notes,book.maxErrorMs);
