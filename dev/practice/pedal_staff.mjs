// Reopen the share address, then inspect the played staff and the actual audio calls.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {readFile} from 'node:fs/promises';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';

const root=fileURLToPath(new URL('../../',import.meta.url));
const site=process.env.CONTINUONET_SITE || resolve(root,'../cbassuarez.github.io');
const pup=createRequire(resolve(site,'package.json'))('puppeteer-core');
const origin='http://127.0.0.1:'+Number(process.argv[2]||8851);
const lab=origin+'/labs/continuonet/';
const info=await (await fetch(lab+'checkpoint.json')).json();
const out=resolve(root,'local/instrument_practice',info.session.slice(0,12));
const report=JSON.parse(await readFile(resolve(out,'pedal.json'),'utf8'));
assert.equal(report.session,info.session);
const ref=report.presets.harpsichord;
assert.ok(ref.url.startsWith(lab) && ref.bass.length===19);
const browser=await pup.launch({headless:true,executablePath:process.env.CHROME_PATH||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--mute-audio','--disable-background-networking']});
try {
  const page=await browser.newPage(),errors=[];
  page.on('pageerror',e=>errors.push(String(e)));
  await page.setViewport({width:1440,height:900});
  await page.goto(ref.url,{timeout:90000});
  await page.waitForSelector('html:not(.loading) #preset',{timeout:90000});
  await page.evaluate(async()=>{
    const {Performance,Keyboard}=await import('./audio.js');
    const add=Performance.prototype.add,note=Keyboard.prototype.note;
    window.keys=[];
    Performance.prototype.add=function(reading,...p){
      window.startAt=this.start;
      window.digest=reading.sha256;
      return add.call(this,reading,...p);
    };
    Keyboard.prototype.note=function(m,a,b,k,...rest){
      if(window.startAt!==undefined)keys.push([m,a-startAt,b-startAt,k]);
      return note.call(this,m,a,b,k,...rest);
    };
  });
  await page.click('#play');
  await page.waitForSelector('[data-sounding="5"]',{timeout:180000});
  const {marks,keys,digest}=await page.evaluate(()=>({
    marks:[...document.querySelectorAll('#hand [data-key]')].map(el=>Number(el.dataset.key)),
    keys:window.keys,digest:window.digest,
  }));
  await page.screenshot({path:resolve(out,'Leonarda-bar-six.png')});
  assert.equal(digest,ref.sha);
  for(const [i,n] of ref.notes.entries()){
    if(n[1]>=ref.bass[5]) break;
    assert.ok(keys[i]?.every((v,j)=>Math.abs(n[j]-v)<1e-7),JSON.stringify({n,call:keys[i]}));
  }
  assert.deepEqual(marks.filter(m=>[61,58].includes(m)),[61,58,61]);
  assert.deepEqual(errors,[]);
  console.log('Bar 6',digest,marks,keys.length,'calls');
} finally {
  await browser.close();
}
