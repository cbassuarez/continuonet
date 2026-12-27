// Compare requested and formerly selected seeds inside both sealed browser workers.
import {readFile,writeFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
const dir=fileURLToPath(new URL('.',import.meta.url)),root=resolve(dir,'../..');
const site=process.env.CONTINUONET_SITE||resolve(root,'../cbassuarez.github.io');
const pup=createRequire(resolve(site,'package.json'))('puppeteer-core');
const load=async f=>JSON.parse(await readFile(resolve(dir,f+'.json')));
const proof=await load('parity');
const issue=proof.direct.failures[0];
const digests=issue.issues.find(v=>v.field==='sha256');
const query={text:'A3*3 | G3:6*3 | F3:6*3 | E3:#3*3',key:'Am',meter:3,passes:4,seed:71302,
  instrument:'harpsichord',bpm:71,timing:'auto',closing:'key',school:'continuo',florid:1,finish:'A2*3',
  study:{mode:'cadence',event:4,direction:'auto',genre:'passacaille'},tries:4};
const result={query};
const browser=await pup.launch({headless:true,executablePath:process.env.CHROME_PATH||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--mute-audio','--disable-background-networking']});
try{
  let old;
  for(const [version,port] of [['prior',8782],['current',8783]]){
    const url='http://127.0.0.1:'+port+'/labs/continuonet/';
    const info=await (await fetch(url+'checkpoint.json')).json();
    const report=version==='prior'?await load('../round033/parity'):proof;
    assert.equal(info.model,report.player.archive);
    const page=await browser.newPage();
    await page.goto(url+'instrument.json');
    await page.evaluate(url=>{
      let seq=0;
      const w=new Worker(url+'worker.js',{type:'module'});
      window.execute=config=>new Promise((ok,fail)=>{
        const id=++seq;
        w.onmessage=({data})=>{
          if(data.failed)fail(new Error(data.failed));
          if(data.id===id)ok(data.result);
        };
        w.onerror=e=>fail(new Error(e.message));
        w.postMessage({id,kind:'realize',config});
      });
    },url);
    const read=config=>page.evaluate(cfg=>execute(cfg),config);
    const first=await read({...query,tries:1});
    const preferred=await read(query);
    const exact=await read({...query,seed:71303,tries:1});
    assert.equal(exact.sha256,digests.expected);
    if(version==='prior'){
      assert.match(first.error,/MR09 committed motions/);
      assert.deepEqual(preferred,exact);
      old=exact;
    }else{
      assert.equal(first.sha256,digests.actual);
      assert.deepEqual(preferred,first);
      assert.deepEqual(exact,old);
    }
    result[version]={session:info.session,archive:info.model,seed:preferred.seed,
      sha256:preferred.sha256,notes:preferred.notes.length,length:preferred.length,
      exact:exact.sha256,error:first.error};
    console.log(version,preferred.seed,preferred.sha256,preferred.notes.length);
    await page.close();
  }
  await writeFile(resolve(dir,'retry.json'),JSON.stringify(result,null,2)+'\n');
}finally{await browser.close();}
