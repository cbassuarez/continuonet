// Observe unseeded score-only generation. Never supply a performance or replace a worker response.
import {createRequire} from 'node:module';
import {readFile,writeFile} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
import {resolve} from 'node:path';
import assert from 'node:assert/strict';

const here=fileURLToPath(new URL('.',import.meta.url));
const root=resolve(here,'../..');
const site=process.env.CONTINUONET_SITE||resolve(root,'../cbassuarez.github.io');
const driver=createRequire(resolve(site,'package.json'))('puppeteer-core');
const lab='http://127.0.0.1:'+Number(process.argv[2]||8777)+'/labs/continuonet/';
const info=await (await fetch(lab+'checkpoint.json')).json();
const target=process.argv[3]||'fresh';
assert.match(target,/^[a-z][a-z0-9-]*$/);
assert.notEqual(target,'live','Keep the original two split recordings for comparison.');
const read=async path=>JSON.parse(await readFile(path));
const data=await read(resolve(root,'local/round028/takes-player-'+info.checkpoint.slice(0,12)+'/links.json'));
assert.equal(data.checkpoint,info.checkpoint);
const browser=await driver.launch({headless:true,executablePath:process.env.CHROME_PATH||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--mute-audio','--disable-background-networking']});
const results={session:info.session,checkpoint:data.checkpoint,scores:{},limit:info.wholeScoreLimit};
try {
  for(const suffix of ['major','minor']){
    const query=new URLSearchParams(data.takes['ground-keys-'+suffix+'-after']);
    query.delete('p');
    const page=await browser.newPage(),errors=[];
    page.on('pageerror',err=>errors.push(err.message));
    await page.evaluateOnNewDocument(()=>{
      const send=Worker.prototype.postMessage,seen=new WeakSet();
      window.sentJobs=[];window.completedJobs=[];window.winners=[];
      Worker.prototype.postMessage=function(job,...rest){
        if(!seen.has(this)){
          seen.add(this);
          this.addEventListener('message',({data})=>{
            if(data?.result?.sha256)completedJobs.push({id:data.id,sha256:data.result.sha256,seed:data.result.seed});
          });
        }
        if(job?.kind==='realize')sentJobs.push({id:job.id,config:job.config});
        return send.call(this,job,...rest);
      };
    });
    await page.goto(lab+'#'+query);
    await page.waitForFunction(()=>!document.documentElement.classList.contains('loading'));
    assert.equal(await page.$('#checkpoint,#local,#r22'),null);
    await page.evaluate(async ()=>{
      const {Performance}=await import('./audio.js');
      const add=Performance.prototype.add;
      Performance.prototype.add=function(reading,opts){
        winners.push({sha256:reading.sha256,opts,seed:reading.seed});
        if(!window.activePlaying){
          window.scheduled=[];
          const note=this.instrument.note;
          const current=this;
          this.instrument.note=function(m,a,b,u,...rest){
            scheduled.push([m,a-current.start,b-current.start,u]);
            return note.call(this,m,a,b,u,...rest);
          };
        }
        window.activePlaying=this;
        return add.call(this,reading,opts);
      };
    });
    await page.click('#play');
    await page.waitForFunction(()=>window.activePlaying?.shown===11&&
      document.querySelector('[data-sounding]')?.dataset.sounding==='3',{timeout:60000});
    const row=await page.evaluate(()=>{
      const {bass,notes}=activePlaying;
      return {winners:winners.map(w=>{
        const job=completedJobs.find(j=>j.sha256===w.sha256);
        return {...w,config:sentJobs.find(j=>j.id===job?.id)?.config};
      }),arrivals:[3,7,11].map(i=>{
        const time=bass[i][0];
        return {i,time,held:notes.filter(([m,on,off])=>m%12===7&&on<time&&off>time).map(n=>n[0]),
          bass:notes.some(([m,on])=>m===43&&on===time),
          thirds:notes.filter(([m,on,off])=>[10,11].includes(m%12)&&on<=time+.32&&off>time+.32).map(n=>n[0])};
      }),positions:bass.length,keys:document.querySelectorAll('#keys-struck [data-key]').length};
    });
    assert.deepEqual(errors,[]);
    assert.equal(row.positions,13);
    assert.equal(row.winners.reduce((n,w)=>n+w.opts.rounds,0),3);
    assert.ok(row.keys&&row.arrivals.every(a=>a.bass));
    if(info.wholeScoreLimit){
      assert.deepEqual(row.winners.map(w=>w.opts),[{count:4,rounds:3,last:true}]);
      await page.waitForFunction(()=>activePlaying.shown===12&&activePlaying.next===activePlaying.notes.length);
      row.audio=await page.evaluate(()=>({
        scheduled,rounds:activePlaying.rounds,finish:activePlaying.bass.at(-1),
        closed:activePlaying.closed,contacts:activePlaying.notes.length,
        error:Math.max(...activePlaying.notes.flatMap((n,i)=>n.map((v,j)=>Math.abs(v-scheduled[i][j])))),
      }));
      assert.ok(row.audio.closed&&row.audio.error<1e-8&&row.audio.contacts===row.audio.scheduled.length);
    }
    for(const {config} of row.winners){
      assert.ok(config?.text?.includes('Ab2:763')&&config.text.includes(suffix==='major'?'G2:85n3':'G2:853'));
      assert.equal(config.tries,4);
    }
    results.scores[suffix]=row;
    console.log(suffix,row.winners.length,row.arrivals);
    await page.click('#stop');
    await page.close();
  }
  const page=await browser.newPage();
  await page.goto(lab+'instrument.json');
  const {cfg}=(await read(resolve(here,'frozen.json'))).test[52];
  const retry=await page.evaluate(async (url,cfg)=>{
    const worker=new Worker(url+'worker.js',{type:'module'});
    function play(tries){
      return new Promise((resolve,reject)=>{
        worker.onmessage=({data})=>{if(data.failed)reject(new Error(data.failed));if(data.id===tries)resolve(data.result);};
        worker.postMessage({id:tries,kind:'realize',config:{...cfg,tries}});
      });
    }
    const a=await play(1),b=await play(4);
    return {error:a.error,seed:b.seed,sha256:b.sha256,n:b.notes?.length};
  },lab,cfg);
  assert.match(retry.error,/MR09 committed motions/);
  assert.ok(retry.seed>cfg.seed&&retry.seed<cfg.seed+4&&retry.n>0);
  results.retry=retry;
  console.log(retry);
  if(info.wholeScoreLimit){
    const prior=await read(resolve(here,'live.json'));
    assert.equal(prior.checkpoint,info.checkpoint);
    results.matched={};
    for(const [name,r] of Object.entries(prior.scores)){
      const [first,last]=r.winners;
      const config={...first.config,passes:first.opts.rounds+last.opts.rounds,finish:last.config.finish};
      const {seed,...expected}=results.scores[name].winners[0].config;
      assert.deepEqual(config,{...expected,seed:first.config.seed});
      const response=await page.evaluate(async (url,config)=>{
        const worker=new Worker(url+'worker.js',{type:'module'});
        try {
          return await new Promise((resolve,reject)=>{
            worker.onmessage=({data})=>{if(data.failed)reject(new Error(data.failed));if(data.id===1)resolve(data.result);};
            worker.onerror=e=>reject(new Error(e.message));
            worker.postMessage({id:1,kind:'realize',config});
          });
        }finally{worker.terminate();}
      },lab,config);
      assert.equal(response.seed,first.seed);
      assert.equal(response.bass.length,13);
      results.matched[name]={winners:[{config,seed:response.seed,sha256:response.sha256,
        opts:{count:4,rounds:3,last:true}}],arrivals:[3,7,11].map(i=>({i,time:response.bass[i]}))};
    }
  }
  await writeFile(resolve(here,target+'.json'),JSON.stringify(results,null,2)+'\n',{flag:'wx'});
} finally {await browser.close();}
