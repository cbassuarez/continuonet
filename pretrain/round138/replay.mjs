// Observe the public saved-take route in a private muted browser with a real-time clock.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {readFile,writeFile} from 'node:fs/promises';
import {resolve} from 'node:path';
import {context} from '../round093/context.mjs';
const {dir,root,local}=context(process.argv[3]||'138');
const origin='http://127.0.0.1:'+Number(process.argv[2]||8839);
const site=process.env.CONTINUONET_SITE||resolve(root,'../cbassuarez.github.io');
const pup=createRequire(resolve(site,'package.json'))('puppeteer-core');
const json=async path=>JSON.parse(await readFile(resolve(dir,path)));
const info=await (await fetch(origin+'/labs/continuonet/checkpoint.json')).json();
const study=await json('takes.json');
assert.equal(info.checkpoint,study.checkpoint);
const source=await json(resolve(local,'takes-'+info.source,'source.json'));
const browser=await pup.launch({headless:true,executablePath:process.env.CHROME_PATH||
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    args:['--mute-audio','--disable-background-networking']});
const out={session:info.session,checkpoint:info.checkpoint,cases:{}};
async function replay(id){
  const expected=source.takes[id].take;
  const page=await browser.newPage(),errors=[];
  page.on('pageerror',err=>errors.push(err.message));
  try{
    await page.goto(origin+'/listen/'+id,{timeout:90000});
    await page.waitForFunction(()=>!document.documentElement.classList.contains('loading'),{timeout:60000});
    assert.equal(await page.$('#local,#checkpoint,#r22'),null);
    await page.evaluate(async()=>{
      const {Keyboard,Performance}=await import('./audio.js');
      const sound=Keyboard.prototype.note,add=Performance.prototype.add;
      window.presses=[];
      Keyboard.prototype.note=function(m,on,off,o,...rest){
        window.presses.push([m,on-window.zero,off-window.zero,o]);
        return sound.call(this,m,on,off,o,...rest);
      };
      Performance.prototype.add=function(t,...rest){
        window.zero=this.start;window.issued=t.notes.length;
        window.schedule=structuredClone(t.bass);
        return add.call(this,t,...rest);
      };
    });
    await page.click('#play');
    await page.waitForFunction(()=>window.issued && document.querySelector('[data-sounding]'),{timeout:46000});
    const count=await page.evaluate(()=>window.issued);
    assert.equal(count,expected.notes.length,id);
    await page.waitForFunction(()=>window.presses.length>=window.issued,{timeout:95000,polling:200});
    const {notes,bass}=await page.evaluate(()=>({notes:window.presses,bass:window.schedule}));
    const order=(a,b)=>Math.round(a[1]*200)-Math.round(b[1]*200)||a[0]-b[0];
    const wanted=expected.notes.slice().sort(order);
    notes.sort(order);
    assert.deepEqual(errors,[]);
    assert.equal(notes.length,wanted.length);
    assert.equal(bass.length,expected.bass.length);
    // Notes falling into the same 5 ms saved tick can change their ordering.
    let worst=Math.max(...bass.map((t,i)=>Math.abs(t-expected.bass[i])));
    for(const [m,a,b,h] of notes){
      const i=wanted.findIndex(([k,x,y,o])=>k===m&&o===h&&Math.abs(x-a)<=.002500001&&Math.abs(y-b)<=.002500001);
      assert.ok(i>=0,JSON.stringify({id,m,a,b,h}));
      const [,x,y]=wanted.splice(i,1)[0];
      worst=Math.max(worst,Math.abs(x-a),Math.abs(y-b));
    }
    assert.equal(wanted.length,0);
    assert.ok(worst<=.002500001);
    console.log(id,notes.length,worst*1000);
    return {contacts:notes.length,bass:bass.length,maxMs:worst*1000};
  }finally{await page.close()}
}
try{
  // Limit simultaneous instruments in the test browser.
  const ids=Object.keys(study.cases);
  for(let i=0;i<ids.length;i+=2){
    const group=ids.slice(i,i+2);
    const results=await Promise.all(group.map(replay));
    group.forEach((id,j)=>out.cases[id]=results[j]);
  }
  await writeFile(resolve(dir,'replay.json'),JSON.stringify(out,null,1)+'\n');
}finally{await browser.close()}
