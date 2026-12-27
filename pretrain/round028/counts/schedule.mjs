// Verify the requested passes and ending at both sides of the short-score limit.
import {createRequire} from 'node:module';
import {fileURLToPath} from 'node:url';
import {resolve} from 'node:path';
import {writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
const dir=fileURLToPath(new URL('.',import.meta.url));
const site=process.env.CONTINUONET_SITE||resolve(dir,'../../../../cbassuarez.github.io');
const puppeteer=createRequire(resolve(site,'package.json'))('puppeteer-core');
const lab=p=>'http://127.0.0.1:'+Number(p)+'/labs/continuonet/';
const whole=lab(process.argv[2]||8778),original=lab(process.argv[3]||8777);
const get=async url=>{const r=await fetch(url);assert.ok(r.ok,url);return Buffer.from(await r.arrayBuffer());};
const info=JSON.parse(await get(whole+'checkpoint.json')),prior=JSON.parse(await get(original+'checkpoint.json'));
assert.equal(info.wholeScoreLimit,32);
const both={};
for(const name of ['','staff.js','audio.js','music.js','character.js','worker.js','players.js','take.js','bridge.py','player.zip']){
  const a=await get(whole+name),b=await get(original+name);
  assert.ok(a.equals(b),name);
  both[name||'index.html']=createHash('sha256').update(a).digest('hex');
}
assert.equal(info.model,both['player.zip']);
assert.equal(info.bridge,both['bridge.py']);
assert.equal(info.checkpoint,prior.checkpoint);
const browser=await puppeteer.launch({headless:true,executablePath:process.env.CHROME_PATH||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--mute-audio','--disable-background-networking']});
const rows=[];
try {
  const inputs=[
    [8,false,8,null],[8,true,1,'A3*3 G3:6*3'],[7,true,7,'A2*3'],
    [0,true,1,'A3*3 G3:6*3'],[1,true,1,null],
  ];
  for(const [n,finish,passes,wanted] of inputs){
    const page=await browser.newPage();
    const query=new URLSearchParams({k:'Am',m:'3/4',n,s:71102,q:71,i:'harpsichord',e:1,
      b:'A3*3 | G3:6*3 | F3:6*3 | E3:#*3',...(finish?{f:'A2*3'}:{})});
    await page.evaluateOnNewDocument(()=>{
      const send=Worker.prototype.postMessage;
      Worker.prototype.postMessage=function(job,...rest){
        if(job?.kind==='realize')window.opening??=job.config;
        return send.call(this,job,...rest);
      };
    });
    await page.goto(whole+'#'+query);
    await page.waitForFunction(()=>!document.documentElement.classList.contains('loading'));
    await page.click('#play');
    await page.waitForFunction(()=>window.opening);
    const cfg=await page.evaluate(()=>opening);
    console.log(n,finish,cfg.passes,cfg.finish);
    assert.equal(cfg.passes,passes);
    assert.equal(cfg.finish??null,wanted);
    assert.equal(cfg.tries,4);
    // In single-pass mode write() includes the closing note in the text.
    assert.equal(cfg.text.endsWith('A2*3'),n===1);
    rows.push({n,finish,passes,text:cfg.text,ending:cfg.finish??null});
    await page.close();
  }
  await writeFile(resolve(dir,'schedule.json'),JSON.stringify({info,original:prior.session,both,rows},null,2)+'\n');
}finally{await browser.close();}
