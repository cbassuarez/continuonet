// Offline render of model contacts through the lab sampler. Nothing plays on system audio.
import assert from 'node:assert/strict';
import {readFile,writeFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
const root=fileURLToPath(new URL('../../',import.meta.url));
const site=process.env.CONTINUONET_SITE || resolve(root,'../cbassuarez.github.io');
const puppeteer=createRequire(resolve(site,'package.json'))('puppeteer-core');
const origin='http://127.0.0.1:'+Number(process.argv[2] || 8769);
const lab=origin+'/labs/continuonet/';
const job=JSON.parse(await readFile(resolve(root,'local/round023/signal.json')));
const info=await (await fetch(lab+'checkpoint.json')).json();
assert.equal(info.source,job.model);
const browser=await puppeteer.launch({
  executablePath:process.env.CHROME_PATH || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  headless:true,args:['--mute-audio','--disable-background-networking']});
try {
  const page=await browser.newPage();
  await page.goto(lab+'instrument.json');
  const out=await page.evaluate(async ({lab,cases})=>{
    const {Keyboard}=await import(lab+'audio.js');
    const sampleRate=44100;
    const frame=t=>Math.floor(t*sampleRate);
    function db(power) {return Math.max(-160,10*Math.log10(power));}
    async function render(voice,stop,notes){
      const c=new OfflineAudioContext(2,frame(stop+.25),sampleRate);
      const k=new Keyboard(c,voice);
      await k.load(new Set(notes.map(n=>n[0])),notes.some(n=>n[3]));
      for (const note of notes) k.note(...note);
      const audio=await c.startRendering();
      return [0,1].map(n=>audio.getChannelData(n));
    }
    const results=[];
    for (const row of cases) {
      const {arms,instrument,window:[start,stop],origin}=row;
      const [a,b]=await Promise.all(arms.map(x=>render(instrument,row.stop,x.notes)));
      function stats(t,u){
        const from=frame(t),to=frame(u);
        let x=0,y=0,d=0,peak=0;
        for(let ch=0;ch<2;ch++) for(let i=from;i<to;i++){
          const v=a[ch][i],w=b[ch][i];
          x+=v*v; y+=w*w; d+=(w-v)**2; peak=Math.max(peak,Math.abs(w-v));
        }
        const scale=1/(2*(to-from));
        return {from:t,to:u,a:db(x*scale),b:db(y*scale),difference:db(d*scale),
          relative:db(d/(.5*(x+y))),peak};
      }
      function level(sound,at,until,hz){
        const from=frame(at),n=frame(until)-from;
        let power=0;
        for(const channel of sound) {
          let re=0,im=0;
          for(let i=0;i<n;i++){
            const weight=(.5-.5*Math.cos(2*Math.PI*i/n)),theta=2*Math.PI*hz*i/sampleRate;
            const v=weight*channel[i+from];
            re+=Math.cos(theta)*v; im+=Math.sin(theta)*v;
          }
          power+=(re*re+im*im)*8/(n*n);
        }
        return db(power*.5);
      }
      const r={case:row.case,instrument,sha:arms.map(x=>x.identity),
        before:stats(start-.20,start-.03),during:stats(start,stop)};
      if(row.case==='bass'){
        const hz=Array.from({length:121},(_,j)=>150+j/4);
        const signal=hz.map(h=>level(a,origin+.02,start-.01,h));
        const fundamental=hz[signal.indexOf(Math.max(...signal))];
        const energy=[a,b].map(x=>level(x,start+.25,stop-.08,fundamental));
        r.fundamental={hz:fundamental,dbfs:energy,delta:energy[1]-energy[0]};
      } else r.attack=stats(origin,origin+.18);
      results.push(r);
    }
    return {sampleRate,results};
  }, {lab,cases:job.cases});
  console.log(JSON.stringify(out,null,2));
  const result={model:info.checkpoint,site:info.site,ui:info.ui,engine:await browser.version(),...out};
  await writeFile(new URL('./signal.json',import.meta.url),JSON.stringify(result,null,2)+'\n');
  for(const r of out.results) {
    assert.ok(r.before.peak<1e-5,'unexpected pre-intervention change');
    assert.ok(r.during.peak>.001,'unresolved signal');
  }
} finally {await browser.close();}
