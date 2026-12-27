// Real Play from an unsaved bass. Observe messages and delivered hands without changing the draw.
import {readFile,writeFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
const home=fileURLToPath(new URL('.',import.meta.url));
const site=process.env.CONTINUONET_SITE||resolve(home,'../../../cbassuarez.github.io');
const pup=createRequire(resolve(site,'package.json'))('puppeteer-core');
const lab='http://127.0.0.1:'+Number(process.argv[2]||8805)+'/labs/continuonet/';
const info=await (await fetch(lab+'checkpoint.json')).json();
const bank=JSON.parse(await readFile(resolve(home,'takes.json')));
assert.equal(info.styleInput,'characterOf.genre');
assert.equal(info.checkpoint,bank.checkpoint);
const browser=await pup.launch({headless:true,executablePath:process.env.CHROME_PATH||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--mute-audio','--disable-background-networking']});
const report={session:info.session,cases:{},errors:[]};
async function play(tag,params,open=false){
  const page=await browser.newPage();
  page.on('pageerror',e=>report.errors.push(e.message));
  await page.evaluateOnNewDocument(()=>{
    const post=Worker.prototype.postMessage;
    window.sentJobs=[];
    Worker.prototype.postMessage=function(job,...rest){
      if(job.kind==='realize'){
        const c=job.config;
        const config={...c};
        if(c.continuation) {
          config.continuation={...c.continuation};
          delete config.continuation.after;
        }
        window.sentJobs.push({config,seed:c.seed,style:c.style,school:c.school,bpm:c.bpm,
          meter:c.meter,keep:c.continuation?.keep,before:c.continuation?.after?.digest});
      }
      return post.call(this,job,...rest);
    };
  });
  try{
    await page.goto(lab+'?seed='+params.get('s')+'#'+params);
    await page.waitForFunction(()=>!document.documentElement.classList.contains('loading'),{timeout:60000});
    assert.equal(await page.$('#local,#checkpoint,#r22'),null);
    await page.evaluate(async()=>{
      const {Performance}=await import('./audio.js'),add=Performance.prototype.add;
      window.heardJobs=[];
      Performance.prototype.add=function(r,opts){
        const trace=r.join29;
        window.heardJobs.push({midi:r.sha256,seed:r.seed,notes:r.notes.length,keep:trace?.keep,
          before:trace?.before,after:trace?.after.digest,closed:trace?.after.body.closed,
          history:trace?.after.body.history30.length,stages:trace?.after.body.stages});
        return add.call(this,r,opts);
      };
    });
    await page.click('#play');
    await page.waitForFunction(count=>window.heardJobs.length>=count,{timeout:45000},open?2:1);
    if(open){
      await page.click('#last');
      await page.waitForFunction(()=>window.heardJobs.at(-1)?.closed,{timeout:45000});
    }
    const record=await page.evaluate(()=>({sent:sentJobs,heard:heardJobs}));
    console.log(tag,record.heard.map(r=>r.midi.slice(0,10)),record.sent.map(r=>r.style));
    assert.ok(record.sent.length&&record.sent.every(s=>(!params.has('g')||s.style===params.get('g'))&&s.bpm===Number(params.get('q'))));
    for(const [i,r] of record.heard.entries()){
      assert.ok(record.sent.some(s=>r.seed>=s.seed&&r.seed<s.seed+4&&(!open||s.keep===r.keep&&
        (r.before??null)===(s.before??null))));
      if(open){
        assert.equal(r.before,i?record.heard[i-1].after:null);
        assert.equal(r.stages,i+1);
        assert.ok(r.history>0&&r.history<=16);
        assert.equal(r.closed,i===record.heard.length-1);
      }
    }
    if(!open){
      // The score's fresh() draws again for multi-pass requests. Bind the check to
      // the actual winning request. replay.py independently regenerates that job.
      assert.equal(record.heard.length,1);
      const [hit]=record.heard;
      const sent=record.sent.find(s=>hit.seed>=s.seed&&hit.seed<s.seed+4);
      assert.equal(sent.config.passes,Number(params.get('n')));
      assert.equal(sent.meter,params.get('m')==='3/4'?3:params.get('m'));
    }
    report.cases[tag]=record;
  }catch(e){
    console.log(await page.evaluate(()=>({sent:window.sentJobs,heard:window.heardJobs,body:document.body.innerText.slice(0,340)})));
    throw e;
  }finally{await page.close();}
}
try{
  for(const [tag,raw] of Object.entries(bank.fragments)){
    if(bank.cases[tag].fixed)continue;
    const params=new URLSearchParams(raw);
    params.delete('p');
    await play(tag,params);
  }
  const {PRESETS}=await import(resolve(site,'public/labs/continuonet/presets.js'));
  const {k,m,g,b,f}=Object.values(PRESETS).flat().find(c=>c.name==='Descending tetrachord');
  await play('descending',new URLSearchParams({k,m,g,b,f,n:'0',s:'71103',i:'harpsichord',
      r:'mixed',q:'80',t:'micro',e:'1'}),true);
  for(const g of ['passacaille','chaconne']){
    await play(g,new URLSearchParams({k:'C',m:'3/4',n:'0',s:'50101',i:'harpsichord',r:'mixed',e:'1',
        q:'80',t:'micro',g,b:'C3*3 | A2*3 | F2*3 | G2*3',f:'C3*3'}),true);
  }
  await play('compound',new URLSearchParams({k:'F',m:'6/8',n:'0',s:'541080',i:'harpsichord',r:'mixed',e:'1',
    q:'80',t:'micro',b:'F2*3 | D3*3 | G2*1.5 Bb2*1.5 | A2:6*1 C3*2',f:'F2*3'}),true);
  assert.deepEqual(report.errors,[]);
  await writeFile(resolve(home,'live.json'),JSON.stringify(report,null,1)+'\n');
}finally{await browser.close();}
