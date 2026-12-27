// Test the ordinary saved score across the actual target. No UI instrumentation is shipped.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {mkdir,readFile,writeFile} from 'node:fs/promises';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
const root=fileURLToPath(new URL('../../',import.meta.url));
const site=process.env.CONTINUONET_SITE || resolve(root,'../cbassuarez.github.io');
const driver=createRequire(resolve(site,'package.json'))('puppeteer-core');
const origin='http://127.0.0.1:'+Number(process.argv[2]||8803);
const info=await (await fetch(origin+'/labs/continuonet/checkpoint.json')).json();
const dir=process.argv[3]||fileURLToPath(new URL('.',import.meta.url));
const source=JSON.parse(await readFile(resolve(dir,'takes.json')));
assert.equal(source.checkpoint,info.checkpoint);
const out=resolve(root,'local/checkpoint',info.session.slice(0,12),'links');
await mkdir(out,{recursive:true});
const browser=await driver.launch({headless:true,executablePath:process.env.CHROME_PATH||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--mute-audio','--disable-background-networking']});
const subset=process.argv.slice(4);
const results=subset.length?JSON.parse(await readFile(resolve(dir,'route.json'))):{session:info.session,probes:{}};
assert.equal(results.session,info.session);
try {
  const probes=source.memoryPairs.flatMap(p=>p.ids.map(id=>[id,p.event]));
  assert.ok(subset.every(x=>probes.some(([id])=>id===x)));
  for(const [name,event] of probes){
    if(subset.length&&!subset.includes(name))continue;
    const page=await browser.newPage();
    const errors=[];
    page.on('pageerror',e=>errors.push(e.message));
    await page.setViewport({width:1140,height:820});
    await page.goto(origin+'/listen/'+name);
    await page.waitForFunction(()=>document.getElementById('taking')?.textContent.includes('shared this take')&&
        !document.documentElement.classList.contains('loading'));
    assert.equal(await page.$('#local,#checkpoint,#r22'),null);
    await page.evaluate(async ()=>{
      const {Keyboard,Performance}=await import('./audio.js');
      const add=Performance.prototype.add;
      Performance.prototype.add=function(...args){
        window.playing=this;
        return add.apply(this,args);
      };
      const note=Keyboard.prototype.note;
      window.strikes=[];
      Keyboard.prototype.note=function(m,on,off,reg,...args){
        strikes.push([m,on,off,reg,this.organ]);
        return note.call(this,m,on,off,reg,...args);
      };
    });
    await page.click('#play');
    await page.waitForFunction(event=>window.playing?.shown===event&&
      Number(document.querySelector('[data-sounding]')?.dataset.sounding)===playing.bass[event][1],
      {timeout:45000},event);
    await new Promise(r=>setTimeout(r,event===5?650:400));
    await page.waitForFunction(event=>{
      const last=playing.bass[event+1]?.[0]??playing.length;
      return playing.shown===event && playing.next>=playing.notes.filter(n=>n[1]<last-.02).length;
    },{timeout:7500},event);
    await page.screenshot({path:resolve(out,name+'.png')});
    const metrics=await page.evaluate(async event=>{
      const {open}=await import('./address.js');
      const {unpack,body}=await import('./take.js');
      const {midiOf,signature}=await import('./music.js');
      const p=new URLSearchParams(location.hash.substring(1));
      const score=open(p),t=unpack(p.get('p'),score);
      const count=t.notes.filter(n=>n[1]<(t.bass[event+1]??t.length)-.02).length;
      const scheduledExactly=strikes.every(([m,a,b,o],i)=>{
          const n=t.notes[i];
          return n[0]===m && n[3]===o && Math.abs(a-playing.start-n[1])<1e-6 && Math.abs(b-playing.start-n[2])<1e-6;
        });
      return {scheduledExactly,round:playing.bass[event][2],local:playing.bass[event][1],body:body(score),
        shownBass:midiOf(score.notes[playing.bass[event][1]],signature(score.key)),
        drawn:document.querySelectorAll('#keys-struck [data-key]').length,
        scheduled:strikes.length,expectedThrough:count,bass:t.bass[event],
        total:t.notes.length,organ:[...new Set(strikes.map(s=>s[4]))]};
    },event);
    await page.click('#stop');
    assert.deepEqual(errors,[]);
    assert.equal(metrics.total,source.cases[name].contacts);
    assert.ok(metrics.drawn&&metrics.scheduled>=metrics.expectedThrough,JSON.stringify({name,metrics}));
    assert.ok(metrics.scheduledExactly,name);
    assert.deepEqual(metrics.organ,[source.cases[name].instrument==='organ']);
    results.probes[name]=metrics;
    console.log(name,metrics);
    await page.close();
    await writeFile(resolve(dir,'route.json'),JSON.stringify(results,null,2)+'\n');
  }
  await writeFile(resolve(dir,'route.json'),JSON.stringify(results,null,2)+'\n');
} finally {await browser.close();}
