// Read-only observations on the local lab. No injected readings, worker answers, clocks or seeds.
import {createRequire} from 'node:module';
import {mkdir,writeFile} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import {resolve} from 'node:path';
import assert from 'node:assert/strict';

const root=fileURLToPath(new URL('../../',import.meta.url));
const site=process.env.CONTINUONET_SITE || resolve(root,'../cbassuarez.github.io');
const puppeteer=createRequire(resolve(site,'package.json'))('puppeteer-core');
const port=Number(process.argv[2]), tag=process.argv[3]||'live';
assert.ok(Number.isInteger(port)&&port>0&&port<=65535);
assert.match(tag,/^[a-z][a-z0-9-]*$/);
const origin='http://127.0.0.1:'+port, lab=origin+'/labs/continuonet/';
const response=await fetch(lab+'checkpoint.json',{redirect:'error'});
assert.ok(response.ok);
const checkpoint=await response.json();
assert.match(checkpoint.session,/^[a-f0-9]{64}$/);
const out=resolve(root,'local/round029');
await mkdir(out,{recursive:true});
const file=resolve(out,tag+'.json');
const cases=[
  {name:'open',rounds:0,count:4,text:'C3*2 F2:6*2 | Ab2:763*2 G2:85n3*2'},
  {name:'counted',rounds:7,count:5,text:'C3*1 G2*1 F2:6*2 | Ab2:763*2 G2:853*2'}
];
const selected=process.argv[4]||'both';
assert.ok(['both','open','counted'].includes(selected));
const report={checkpoint,checks:{},passed:false};
const close=(a,b,label)=>assert.ok(Math.abs(a-b)<1e-7,label+' ('+a+' vs '+b+')');
const digest=/^[a-f0-9]{64}$/;
function canonical(x,pythonFloat,key){
  if(Array.isArray(x))return '['+x.map(v=>canonical(v,pythonFloat)).join(',')+']';
  if(x && typeof x==='object')return '{'+Object.keys(x).sort().map(k=>
    JSON.stringify(k)+':'+canonical(x[k],pythonFloat,k)).join(',')+'}';
  if(pythonFloat && ['d','pace'].includes(key) && Number.isInteger(x))return x+'.0';
  return JSON.stringify(x);
}
const fingerprint=(body,asFloat)=>createHash('sha256').update(canonical(body,asFloat)).digest('hex');
function checkNotes(actual,expected,label){
  assert.equal(actual.length,expected.length,label+' count');
  let max=0;
  for(let i=0;i<expected.length;i++){
    assert.equal(actual[i].length,4);
    for(let j=0;j<4;j++)max=Math.max(max,Math.abs(actual[i][j]-expected[i][j]));
  }
  assert.ok(max<1e-7,label+' worst mismatch '+max);
  return max;
}

function verify(r,test){
  assert.deepEqual(r.errors,[]);
  assert.match(r.title,/ContinuoNet/);
  assert.ok(r.done && r.closed && r.scoreCleared && r.shown===r.bass.length-1);
  assert.ok(r.adds.length>=2,'expected multiple independently scheduled segments');
  if(test.rounds){
    assert.equal(r.roundStarts.length,test.rounds);
    assert.ok(r.bass.length>32);
  }else{
    assert.ok(r.lastRequested && r.lastRequested.round===2 && r.lastAnnounced);
    assert.ok(r.roundStarts.length>=3);
  }
  const expected=[],bass=[],starts=[],jobs=new Set();
  let after=null,length=0;
  r.joins=[];
  for(const [i,part] of r.adds.entries()){
    const {reading:v,opts:{rounds,count,last}}=part;
    const hit=r.completed.find(j=>j.result?.sha256===v.sha256 && j.result.seed===v.seed &&
      j.result.join29?.after?.digest===v.join29?.after?.digest && !jobs.has(j.id));
    assert.ok(hit,'winning worker response at stage '+(i+1));
    jobs.add(hit.id);
    const raw=hit.result, c=r.sent.find(s=>s.id===hit.id)?.config, j=raw.join29;
    assert.ok(c?.continuation && j?.after?.body,'missing continuation at stage '+(i+1));
    assert.equal(c.text,test.text);
    assert.equal(c.key,'Cm');
    assert.equal(c.tries,4);
    assert.equal(c.instrument,'harpsichord');
    assert.ok(raw.seed>=c.seed&&raw.seed<c.seed+c.tries);
    assert.equal(count,test.count);
    assert.equal(last,i===r.adds.length-1);
    assert.deepEqual(v.join29,j);
    assert.deepEqual(c.continuation.after??null,after);
    assert.equal(j.before,after?.digest??null);
    assert.equal(j.source,raw.sha256);
    assert.match(j.after.digest,digest);
    assert.ok([false,true].some(f=>fingerprint(j.after.body,f)===j.after.digest),'history digest mismatch');
    assert.equal(j.after.body.version,29);
    assert.equal(j.after.body.stages,i+1);
    assert.equal(j.after.body.closed,last);
    assert.equal(j.after.body.instrument,c.instrument);
    const stay=count*rounds, keep=last?null:stay;
    assert.equal(c.continuation.keep??null,keep);
    assert.equal(j.keep??null,keep);
    assert.ok(Number.isInteger(j.pause_ms) && j.pause_ms>=0 && j.pause_ms<=80);
    if(!i)assert.equal(j.pause_ms,0);
    const pause=j.pause_ms/1000, start=length+pause, cut=last?Infinity:raw.bass[stay];
    close(raw.bass[0],0,'raw first bass');
    close(v.length,raw.length+pause,'duration shift');
    assert.equal(raw.bass.length,v.bass.length);
    raw.bass.forEach((t,n)=>close(v.bass[n],t+pause,'bass shift'));
    const error=checkNotes(v.notes,raw.notes.map(([m,t,u,h])=>[m,t+pause,u+pause,h]),'note shift');
    close(part.before,length,'prior scheduled end');
    close(part.roundStart,start,'first new round versus prior end plus planned pause');
    const kept=raw.notes.filter(n=>n[1]<cut-.01).sort((a,b)=>a[1]-b[1]);
    assert.equal(kept.length,j.notes,'retained contact count');
    expected.push(...kept.map(([m,t,u,h])=>[m,start+t,start+Math.min(cut,u),h]));
    assert.equal(last?raw.bass.length:stay,stay+Number(last));
    for(const [n,t] of raw.bass.slice(0,stay+Number(last)).entries()){
      if(n<stay&&n%count===0)starts.push(start+t);
      bass.push([start+t,n<stay?n%count:count,starts.length]);
    }
    length=start+(last?raw.length:cut);
    close(part.end,length,'end after add');
    assert.equal(part.closed,last);
    r.joins.push({stage:i+1,id:hit.id,seed:raw.seed,sha256:raw.sha256,mode:j.mode,
      before:j.before,after:j.after.digest,priorEnd:part.before,roundStart:part.roundStart,
      pause_ms:j.pause_ms,observed_ms:1000*(part.roundStart-part.before),notes:j.notes,
      shiftError:error,rounds,last});
    after=j.after;
  }
  close(length,r.length,'complete duration');
  assert.equal(r.bass.length,bass.length);
  assert.equal(r.roundStarts.length,starts.length);
  starts.forEach((v,i)=>close(r.roundStarts[i],v,'round start'));
  r.transportError=checkNotes(r.notes,expected,'transport');
  r.samplerError=checkNotes(r.scheduled,expected,'instrument.note');
  r.follow=bass.map(([t,index,round],i)=>{
    const actual=r.bass[i];
    close(actual[0],t,'bass position');
    assert.deepEqual(actual.slice(1),[index,round]);
    const rows=r.frames.filter(f=>f.shown===i&&f.mark===String(index)&&f.time>=t-.001&&f.time<(bass[i+1]?.[0]??length));
    assert.ok(rows.length&&rows[0].time-t<.4,'score at bass '+i);
    const rms=Math.max(...rows.map(f=>f.rms)), keys=Math.max(...rows.map(f=>f.keys));
    assert.ok(rms>.001&&keys>0,'visible keys and Web Audio at bass '+i);
    return {index,round,t,lag:rows[0].time-t,rms,keys};
  });
  assert.equal(r.bass.at(-1)[1],test.count);
  r.positivePauses=r.joins.filter(s=>s.pause_ms>0).length;
  r.passed=true;
}

function observeWorkers(){
  const send=Worker.prototype.postMessage, hooks=new WeakSet(), connect=AudioNode.prototype.connect;
  const log=window.observed={sent:[],completed:[],adds:[],scheduled:[],frames:[]};
  Worker.prototype.postMessage=function(job,...args){
    if(!hooks.has(this)){
      hooks.add(this);
      this.addEventListener('message',({data})=>{
        if(data?.result && log.sent.some(r=>r.id===data.id))log.completed.push(structuredClone(data));
      },true);
    }
    if(job?.kind==='realize')log.sent.push(structuredClone(job));
    return send.call(this,job,...args);
  };
  AudioNode.prototype.connect=function(target,...rest){
    if(target===this.context.destination){
      window.outputTap=this.context.createAnalyser();
      connect.call(this,window.outputTap);
    }
    return connect.call(this,target,...rest);
  };
}

async function observePlaying(){
  const {Performance}=await import('./audio.js'), add=Performance.prototype.add;
  const log=window.observed;
  Performance.prototype.add=function(reading,opts){
    if(!window.concert){
      window.concert=this;
      const note=this.instrument.note, owner=this;
      this.instrument.note=function(m,on,off,rank,...extra){
        log.scheduled.push([m,on-owner.start,off-owner.start,rank]);
        return note.call(this,m,on,off,rank,...extra);
      };
    }
    const entry={reading:structuredClone(reading),opts:{...opts},before:this.length,at:this.now};
    log.adds.push(entry);
    const index=this.rounds.length;
    const answer=add.call(this,reading,opts);
    Object.assign(entry,{end:this.length,closed:this.closed,roundStart:this.rounds[index]});
    return answer;
  };
  let data;
  window.observerTimer=setInterval(()=>{
    const p=window.concert, tap=window.outputTap;
    if(!p||!tap||p.now<0||p.instrument.context.state!=='running')return;
    data??=new Float32Array(tap.fftSize);
    tap.getFloatTimeDomainData(data);
    const rms=Math.sqrt(data.reduce((s,x)=>s+x*x,0)/data.length);
    const status=document.querySelector('#status').value;
    if(status.includes('the last.'))log.lastAnnounced=true;
    log.frames.push({time:p.now,rms,shown:p.shown,mark:document.querySelector('[data-sounding]')?.dataset.sounding,
      keys:document.querySelectorAll('#keys-struck [data-key]').length});
  },40);
  document.querySelector('#last').addEventListener('click',()=>{
    const p=window.concert;
    log.lastRequested={round:p.bass[p.shown][2],time:p.now,status:document.querySelector('#status').value};
  },true);
}

function snapshot(){
  clearInterval(window.observerTimer);
  const p=window.concert;
  return {...window.observed,title:document.title,url:location.href,status:document.querySelector('#status')?.value,
    scoreCleared:!document.querySelector('[data-sounding]'),done:document.querySelector('#during')?.hidden,
    roundStarts:p?.rounds,bass:p?.bass,notes:p?.notes,length:p?.length,shown:p?.shown,closed:p?.closed};
}

const browser=await puppeteer.launch({headless:true,executablePath:process.env.CHROME_PATH||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--mute-audio','--disable-background-networking']});
try{
  for(const test of cases.filter(t=>selected==='both'||t.name===selected)){
    const page=await browser.newPage(), errors=[];
    const row=report.checks[test.name]={test,errors,passed:false};
    page.on('pageerror',err=>errors.push(err.message));
    page.on('request',req=>{
      const u=new URL(req.url());
      if(u.protocol.startsWith('http')&&u.origin!==origin)errors.push('external '+u.href);
    });
    const hash=new URLSearchParams({k:'Cm',m:'4/4',n:test.rounds,s:71102,b:test.text,i:'harpsichord',
      q:76,t:'micro',r:'mixed',c:'key',f:'C3*4',e:1});
    try{
      await page.setViewport({width:1340,height:844});
      await page.evaluateOnNewDocument(observeWorkers);
      await page.goto(lab+'#'+hash);
      await page.waitForFunction(()=>!document.documentElement.classList.contains('loading'),{timeout:60000});
      assert.equal(await page.$('#local,#checkpoint,#r22'),null);
      assert.equal(await page.$eval('#passes',e=>Number(e.value)),test.rounds);
      assert.equal(await page.$$eval('g[data-note]',els=>new Set(els.map(e=>e.dataset.note)).size),test.count+1);
      await page.evaluate(observePlaying);
      await page.click('#play');
      await page.waitForSelector('[data-sounding="0"]',{timeout:90000});
      if(!test.rounds){
        await page.waitForFunction(()=>window.concert?.bass[concert.shown]?.[2]===2&&
          document.querySelector('#status').value.includes('Round 2.')&&!document.querySelector('#last').disabled,
          {timeout:45000});
        await page.click('#last');
      }
      await page.waitForFunction(()=>window.concert && document.querySelector('#during').hidden,
        {timeout:test.rounds?150000:105000});
      Object.assign(row,await page.evaluate(snapshot));
      verify(row,test);
      console.log(test.name,'verified',row.follow.length,'bass positions and',row.scheduled.length,
        'scheduled contacts. Join delays in ms',row.joins.map(s=>s.pause_ms));
    }catch(e){
      if(!row.frames)Object.assign(row,await page.evaluate(snapshot).catch(()=>({})));
      row.error=String(e);
      console.error(test.name,row.status,row.error,errors);
      process.exitCode=1;
    }finally{
      await page.close();
      await writeFile(file,JSON.stringify(report)+'\n');
    }
  }
  report.passed=Object.values(report.checks).every(r=>r.passed);
  report.positivePauses=Object.values(report.checks).reduce((s,r)=>s+(r.positivePauses||0),0);
  if(!report.positivePauses)console.warn('No nonzero pause observed. Positive-shift branch remains untested.');
  await writeFile(file,JSON.stringify(report)+'\n');
  console.log(file);
}finally{await browser.close();}
