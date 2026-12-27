// Listen to the ordinary counted path. Observe the worker and audio calls without
// supplying seeds, changing the reader or replaying any saved notes.
import {readFile,writeFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
const dir=fileURLToPath(new URL('.',import.meta.url));
const site=process.env.CONTINUONET_SITE||resolve(dir,'../../../cbassuarez.github.io');
const pup=createRequire(resolve(site,'package.json'))('puppeteer-core');
const base='http://127.0.0.1:'+Number(process.argv[2]||8821)+'/labs/continuonet/';
const record=resolve(dir,process.argv[3]||'.');
const spec=JSON.parse(await readFile(resolve(record,'candidate.json')));
const log=resolve(record,'../../local',record.split('/').at(-1));
const info=await (await fetch(base+'checkpoint.json')).json();
assert.equal(info.checkpoint,spec.checkpoint);
const params=new URLSearchParams(JSON.parse(await readFile(resolve(dir,'../round073/fresh.json'))).observed.ground.path.split('#')[1]);
params.set('b',params.get('b').split(' | ').slice(0,4).join(' | '));
params.set('n',5);
const url=base+'#'+params;
const browser=await pup.launch({headless:true,executablePath:process.env.CHROME_PATH||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--mute-audio','--disable-background-networking']});
const report={url,checkpoint:info.checkpoint,session:info.session,errors:[],parts:[]};
let capture;
try{
  const page=await browser.newPage();
  page.on('pageerror',e=>report.errors.push(e.message));
  page.on('console',msg=>{if(msg.type()==='warn'||msg.type()==='warning')console.log('warning',msg.text().slice(0,118))});
  await page.evaluateOnNewDocument(()=>{
    const post=Worker.prototype.postMessage;
    const workers=new Map();
    window.requests=[];window.answers=[];window.joined=[];window.depressed=[];window.shown=[];
    Worker.prototype.postMessage=function(job,...args){
      if(job.kind==='realize'){
        if(!workers.has(this)){
          const worker=workers.size;
          workers.set(this,worker);
          this.addEventListener('message',({data:{id,result}})=>{
            if(result?.join29||result?.error)answers.push({worker,id,result});
          });
        }
        requests.push({worker:workers.get(this),id:job.id,config:structuredClone(job.config)});
      }
      return post.call(this,job,...args);
    };
  });
  await page.goto(url,{timeout:90000});
  await page.waitForFunction(()=>!document.documentElement.classList.contains('loading'),{timeout:80000});
  assert.equal(await page.$('#local,#checkpoint,#r22'),null);
  await page.evaluate(async()=>{
    const {Performance}=await import('./audio.js'),add=Performance.prototype.add;
    Performance.prototype.add=function(r,o){
      if(!window.observed){
        window.observed=this;
        const play=this.instrument.note,bass=this.onBass;
        const first=this.start;
        this.instrument.note=function(m,on,off,octave,...args){
          depressed.push([m,on-first,off-first,octave]);
          return play.call(this,m,on,off,octave,...args);
        };
        this.onBass=function(i,j){shown.push([i,j]);return bass.call(this,i,j)};
      }
      const before=this.notes.length,available=this.length-this.now;
      const result=add.call(this,r,o);
      joined.push({count:o.count,last:o.last,rounds:o.rounds,midi:r.sha256,after:r.join29?.after?.digest,
        pressed:this.notes.length-before,available,length:this.length,seed:r.seed});
      return result;
    };
  });
  await page.click('#play');
  const snapshot=async()=>await page.evaluate(()=>({joined,requests,answers,depressed,shown,
    state:document.querySelector('#during').hidden,
    bass:window.observed?.bass,notes:window.observed?.notes,closed:window.observed?.closed,
    message:document.body.innerText.split('\n').filter(x=>/try again|press play|late\b/i.test(x))}));
  try{
    await page.waitForSelector('[data-sounding]',{timeout:120000});
    await page.waitForFunction(()=>document.getElementById('during').hidden,{timeout:180000});
  }finally{
    capture=await snapshot();
    const raw=JSON.stringify(capture);
    report.digest=createHash('sha256').update(raw).digest('hex');
    report.local='joined-'+report.digest.slice(0,12)+'.json';
    await writeFile(resolve(log,report.local),raw);
    console.log(report.local,capture.joined.map(x=>x.seed),capture.message,capture.depressed.length);
  }
  const {joined,requests,answers,depressed,shown,bass,notes,closed,state}=capture;
  assert.equal(joined.length,5);
  let prior=null,total=0;
  for(const [j,row]of joined.entries()){
    const last=j===joined.length-1;
    assert.equal(row.last,last);
    assert.equal(row.rounds,1);assert.equal(row.count,8);
    const win=answers.find(({result:r})=>r?.join29?.after?.digest===row.after&&r.sha256===row.midi);
    const {config}=requests.find(r=>r.id===win.id&&r.worker===win.worker);
    const join=win.result.join29;
    assert.equal(join.before,prior?.digest??null);
    assert.deepEqual(config.continuation.after,prior);
    assert.equal(config.continuation.keep,last?null:8);
    assert.equal(config.style,'chaconne');assert.equal(config.meter,3);
    assert.ok(config.text.includes('G2:n3')&&!config.study&&!config.stroke);
    prior=join.after;
    const {closed,stages,pulse72}=prior.body;
    assert.equal(closed,last);
    assert.equal(stages,j+1);
    if(j&&!last)assert.equal(pulse72.bass.length,8);
    if(j)assert.ok(row.available>=.12);
    report.parts.push({...row,stage:stages,older:pulse72?.bass.length||0,pause:join.pause_ms});
    total+=row.pressed;
  }
  assert.ok(closed&&state);
  assert.deepEqual(report.errors,[]);
  assert.equal(total,notes.length);
  assert.equal(total,depressed.length);
  for(const [j,[m,on,off,u]]of depressed.entries()){
    const [key,start,end,upper]=notes[j];
    assert.ok(key===m&&u===upper&&Math.abs(start-on)+Math.abs(end-off)<1e-8&&end>start);
  }
  assert.deepEqual(shown,bass.map(([t,i,j])=>[i,j]));
  assert.equal(shown.length,41);
  Object.assign(report,{attacks:total,frames:shown.length,requests:requests.length,errors:report.errors,
    successful:answers.filter(q=>q.result?.join29).length,seconds:joined.at(-1).length});
  await writeFile(resolve(record,'stream.json'),JSON.stringify(report,null,1)+'\n');
  console.log(report.frames,report.attacks,report.seconds);
}finally{await browser.close()}
