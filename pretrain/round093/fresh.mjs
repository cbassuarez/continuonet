// Compare a fresh single pass with its native reply, the worker and the real scheduler.
import {readFile,writeFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
import {resolve} from 'node:path';
import {context} from './context.mjs';
import assert from 'node:assert/strict';
const {dir,previous,local,version}=context(process.argv[4]);
const site=process.env.CONTINUONET_SITE||resolve(dir,'../../../cbassuarez.github.io');
const pup=createRequire(resolve(site,'package.json'))('puppeteer-core');
const lab='http://127.0.0.1:'+Number(process.argv[2]||8824)+'/labs/continuonet/';
const info=await (await fetch(lab+'checkpoint.json')).json();
const prior=process.argv[3]==='before';
const bank=JSON.parse(await readFile(resolve(dir,prior?'before.json':'takes.json')));
const expected=JSON.parse(await readFile(resolve(dir,prior?'../round089':'.','candidate.json')));
assert.equal(info.checkpoint,expected.checkpoint);
const files=resolve(dir,local,'takes-player-'+bank.checkpoint.slice(0,12));
const codec=JSON.parse(await readFile(resolve(files,'links.json')));
assert.equal(codec.checkpoint,bank.checkpoint);
assert.deepEqual(Object.keys(codec.takes),Object.keys(bank.cases));
bank.fragments=codec.takes;
const config=JSON.parse(await readFile(resolve(files,'source.json')));
const browser=await pup.launch({headless:true,executablePath:process.env.CHROME_PATH||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--mute-audio','--disable-background-networking']});
const report={session:info.session,checkpoint:info.checkpoint,codecMs:codec.maxErrorMs,observed:{},errors:[]};
try{
  for(const id of Object.keys(bank.cases).filter(k=>bank.cases[k].ordinary)){
    const name=id.slice(('source-r'+version+'-').length);
    const params=new URLSearchParams(bank.fragments[id]);
    params.delete('p');
    assert.ok(Number(params.get('s'))<=999999&&params.get('n')==='1');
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
    const path='?seed='+params.get('s')+'#'+params;
    await page.goto(lab+path,{timeout:90000});
    await page.waitForFunction(()=>!document.documentElement.classList.contains('loading'),{timeout:60000});
    assert.equal(await page.$('#local,#checkpoint,#r22'),null);
    await page.evaluate(async()=>{
      const {Performance,Keyboard}=await import('./audio.js'), add=Performance.prototype.add;
      const note=Keyboard.prototype.note;
      window.keys=[];
      Keyboard.prototype.note=function(m,a,b,rank,...args){
        window.keys.push([m,a-window.anchor,b-window.anchor,rank]);
        return note.call(this,m,a,b,rank,...args);
      };
      Performance.prototype.add=function(r,...args){
        window.anchor=this.start;
        window.hit={midi:r.sha256,seed:r.seed,notes:r.notes.length,bass:r.bass};
        window.scheduled=structuredClone(r.notes);
        return add.call(this,r,...args);
      };
    });
    await page.click('#play');
    await page.waitForFunction(()=>window.hit&&document.querySelector('[data-sounding]'),{timeout:120000});
    const r=await page.evaluate(()=>({sent:jobs,hit,replies}));
    // Compare the row handed to the scheduler, beyond its digest.
    const scheduled=await page.evaluate(()=>window.scheduled);
    const expectedNotes=config.takes[id].take.notes;
    assert.equal(scheduled.length,expectedNotes.length);
    let max=0;
    for(const [index,n]of scheduled.entries()){
      const [m,a,b,h]=expectedNotes[index];
      assert.equal(m,n[0]);
      assert.equal(h,n[3]);
      max=Math.max(max,Math.abs(a-n[1]),Math.abs(b-n[2]));
    }
    assert.ok(max<1e-8,[id,max].join(' '));
    r.maxSeconds=max;
    if(bank.cases[id].witness?.length){
      const notes=bank.cases[id].witness;
      await page.waitForFunction(n=>window.keys.some(([m,a])=>m===n[0]&&Math.abs(a-n[1])<1e-7),
          {timeout:125000},notes.at(-1));
      const actual=await page.evaluate(()=>window.keys);
      r.struck=notes.map(([m,a,b,h])=>{
        const heard=actual.filter(([key,u,v,rank])=>m===key&&h===rank&&Math.abs(a-u)<1e-7&&Math.abs(b-v)<1e-7);
        assert.equal(heard.length,1,id);
        return heard[0];
      });
    }
    r.path=path;
    assert.ok(r.sent.length && r.sent.every(c=>!c.stroke && !c.study && !c.ending));
    assert.ok(r.sent.some(c=>c.seed===r.hit.seed&&c.passes===Number(params.get('n'))));
    assert.deepEqual(r.hit,r.replies.find(x=>x.seed===r.hit.seed));
    assert.equal(r.hit.bass.length,bank.cases[id].events);
    r.fixed=params.get('n')==='1';
    r.identical=r.hit.midi===bank.cases[id].sha256;
    console.log(id,r.identical,r.hit.midi,r.sent.map(c=>c.style));
    if(!r.identical)console.log('configuration',JSON.stringify(r.sent));
    assert.equal(r.sent[0].style,config.takes[id].config.style);
    assert.equal(r.sent[0].instrument,config.takes[id].config.instrument);
    if(version==='104')assert.equal(r.sent[0].florid,config.takes[id].config.florid);
    if(r.fixed){
      assert.equal(r.hit.seed,bank.cases[id].seed);
      assert.ok(r.identical,id);
    }
    report.observed[name]=r;
    await page.click('#stop');
    await page.close();
  }
  assert.equal(report.errors.length,0);
  await writeFile(resolve(dir,prior?'fresh089.json':'fresh.json'),JSON.stringify(report,null,1)+'\n');
}finally{await browser.close();}
