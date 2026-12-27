// Compare the score's Play with the actual worker reply, including random multi-pass seeds. No saved playback.
import {readFile,writeFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
const dir=fileURLToPath(new URL('.',import.meta.url));
const site=process.env.CONTINUONET_SITE||resolve(dir,'../../../cbassuarez.github.io');
const pup=createRequire(resolve(site,'package.json'))('puppeteer-core');
const lab='http://127.0.0.1:'+Number(process.argv[2]||8813)+'/labs/continuonet/';
const info=await (await fetch(lab+'checkpoint.json')).json();
const bank=JSON.parse(await readFile(resolve(dir,'takes.json')));
assert.equal(info.checkpoint,bank.checkpoint);
const browser=await pup.launch({headless:true,executablePath:process.env.CHROME_PATH||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--mute-audio','--disable-background-networking']});
const report={session:info.session,observed:{},errors:[]};
try{
  for(const name of ['through','neighbor','together','major','minor','circle','flourish','binding','repeat']){
    const id='source-r064-'+name;
    const params=new URLSearchParams(bank.fragments[id]);
    params.delete('p');
    const page=await browser.newPage();
    page.on('pageerror',e=>report.errors.push(e.message));
    await page.evaluateOnNewDocument(()=>{
      const post=Worker.prototype.postMessage;
      window.jobs=[];window.replies=[];
      const tracked=new WeakSet();
      Worker.prototype.postMessage=function(job,...args){
        if(job.kind==='realize'){
          window.jobs.push(structuredClone(job.config));
          if(!tracked.has(this)){
            tracked.add(this);
            this.addEventListener('message',({data})=>{
              const r=data.result;
              if (r?.sha256) window.replies.push({midi:r.sha256,seed:r.seed,notes:r.notes.length,bass:r.bass});
            });
          }
        }
        return post.call(this,job,...args);
      };
    });
    await page.goto(lab+'?seed='+params.get('s')+'#'+params);
    await page.waitForFunction(()=>!document.documentElement.classList.contains('loading'),{timeout:60000});
    assert.equal(await page.$('#local,#checkpoint,#r22'),null);
    await page.evaluate(async()=>{
      const {Performance}=await import('./audio.js'), add=Performance.prototype.add;
      Performance.prototype.add=function(r,...args){
        window.hit={midi:r.sha256,seed:r.seed,notes:r.notes.length,bass:r.bass};
        return add.call(this,r,...args);
      };
    });
    await page.click('#play');
    await page.waitForFunction(()=>window.hit&&document.querySelector('[data-sounding]'),{timeout:45000});
    const r=await page.evaluate(()=>({sent:jobs,hit,replies}));
    assert.ok(r.sent.length && r.sent.every(c=>!c.stroke && !c.study && !c.ending));
    assert.ok(r.sent.some(c=>c.seed===r.hit.seed&&c.passes===Number(params.get('n'))));
    assert.deepEqual(r.hit,r.replies.find(x=>x.seed===r.hit.seed));
    assert.equal(r.hit.bass.length,bank.cases[id].events);
    r.fixed=params.get('n')==='1';
    r.identical=r.hit.midi===bank.cases[id].sha256;
    console.log(id,r.identical,r.hit.midi,r.sent.map(c=>c.style));
    if(r.fixed){
      assert.equal(r.hit.seed,bank.cases[id].seed);
      assert.ok(r.identical,id);
    }
    report.observed[name]=r;
    await page.click('#stop');
    await page.close();
  }
  assert.equal(report.errors.length,0);
  await writeFile(resolve(dir,'fresh.json'),JSON.stringify(report,null,1)+'\n');
}finally{await browser.close();}
