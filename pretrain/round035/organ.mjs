// R034 sampler with exact native contact times, including keys outside the editor.
import {readFile,writeFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
const dir=fileURLToPath(new URL('.',import.meta.url)),root=resolve(dir,'../..');
const site=process.env.CONTINUONET_SITE||resolve(root,'../cbassuarez.github.io');
const pup=createRequire(resolve(site,'package.json'))('puppeteer-core');
const url='http://127.0.0.1:8783/labs/continuonet/';
const info=await (await fetch(url+'checkpoint.json')).json();
const source=JSON.parse(await readFile(resolve(root,'local/round035/takes-study/keyboard.json')));
assert.equal(info.checkpoint,source.checkpoint);
const browser=await pup.launch({headless:true,executablePath:process.env.CHROME_PATH||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--mute-audio','--disable-background-networking']});
const result={checkpoint:info.checkpoint,session:info.session,pairs:[]};
try{
  const page=await browser.newPage();
  await page.goto(url+'instrument.json');
  for(const [a,b,i] of source.probes){
    const pair=[source.takes[a].take,source.takes[b].take];
    assert.deepEqual(pair[0].bass,pair[1].bass);
    const start=pair[0].bass[i],cut=pair[0].bass[i+1];
    const probe=await page.evaluate(async (url,pair,start,cut)=>{
      const {Keyboard}=await import(url+'audio.js');
      const rate=44100, tick=t=>Math.round(t*rate);
      const render=async t=>{
        const c=new OfflineAudioContext(2,tick(cut+1.2),rate);
        const k=new Keyboard(c,'organ');
        const ns=t.notes.filter(n=>n[1]<cut+1.2);
        await k.load(new Set(ns.map(n=>n[0])),ns.some(n=>n[3]));
        for(const n of ns)k.note(...n);
        const track=await c.startRendering();
        return [0,1].map(i=>track.getChannelData(i));
      };
      const left=await render(pair[0]),right=await render(pair[1]),again=await render(pair[0]);
      function diff(u,v){
        let power=0,base=0,peak=0,nullPeak=0;
        for(let k=0;k<2;k++)for(let j=tick(u);j<tick(v);j++){
          const x=left[k][j],y=right[k][j];
          peak=Math.max(peak,Math.abs(x-y));nullPeak=Math.max(nullPeak,Math.abs(x-again[k][j]));
          power+=(x-y)**2;base+=(x*x+y*y)/2;
        }
        return {peak,nullPeak,relativeDb:10*Math.log10(Math.max(1e-16,power/base))};
      }
      // The organ starts crossing to its recorded tail up to 120 ms
      // before note-off. Preserve the original 80 ms test as well.
      return {before:diff(0,start-.20),before80:diff(0,start-.08),
        release:diff(start-.20,start),approach:diff(start,cut),arrival:diff(cut,cut+1.2)};
    },url,pair,start,cut);
    console.log(probe);
    assert.ok(probe.before.peak<1e-5);
    for(const k of ['approach','arrival'])assert.ok(probe[k].peak>Math.max(.001,100*probe[k].nullPeak));
    result.pairs.push({a,b,start,cut,...probe});
    console.log(a,probe.before.peak,probe.approach.peak,probe.arrival.peak);
  }
  await writeFile(resolve(dir,'organ.json'),JSON.stringify(result,null,2)+'\n');
}finally{await browser.close();}
