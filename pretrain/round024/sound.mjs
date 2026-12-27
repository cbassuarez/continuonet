// Test the existing shared-take receipt and the audible effect around the selected release.
import {readFile,writeFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
const root=fileURLToPath(new URL('../../',import.meta.url));
const site=process.env.CONTINUONET_SITE || resolve(root,'../cbassuarez.github.io');
const pup=createRequire(resolve(site,'package.json'))('puppeteer-core');
const origin='http://127.0.0.1:'+Number(process.argv[2]??8770);
const url=origin+'/labs/continuonet/';
const report=process.argv[3]||fileURLToPath(new URL('.',import.meta.url));
const source=JSON.parse(await readFile(resolve(report,'takes.json')));
const info=await (await fetch(url+'checkpoint.json')).json();
assert.equal(info.checkpoint,source.checkpoint);
const browser=await pup.launch({headless:true,executablePath:process.env.CHROME_PATH ||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--mute-audio','--disable-background-networking']});
const results={checkpoint:info.checkpoint,codec:[],contrasts:{}};
try {
  const page=await browser.newPage();
  const errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.goto(url+'instrument.json');
  const decoded={};
  for(const [name,entry] of Object.entries(source.cases)){
    const target=await fetch(origin+'/listen/'+name,{redirect:'manual'});
    assert.equal(target.status,302);
    const hash=target.headers.get('location').split('#')[1];
    const take=await page.evaluate(async (url,hash)=>{
      const {open}=await import(url+'address.js');
      const {unpack}=await import(url+'take.js');
      const params=new URLSearchParams(hash);
      return unpack(params.get('p'),open(params));
    },url,hash);
    assert.equal(take.notes.length,entry.contacts);
    assert.equal(take.bass.length,entry.events);
    decoded[name]=take;
    results.codec.push(name);
  }
  for(const [lag,r] of Object.entries(source.comparisons)){
    const takes=[];
    for(const suffix of ['full','hidden']){
      const path=origin+'/listen/memory-'+lag+'-'+suffix;
      await page.goto('about:blank');
      await page.goto(path);
      await page.waitForFunction(()=>document.getElementById('taking')?.textContent.includes('shared this take'));
      await page.waitForFunction(()=>!document.documentElement.classList.contains('loading'));
      takes.push(await page.evaluate(async url=>{
        const {open}=await import(url+'address.js');
        const {unpack}=await import(url+'take.js');
        const params=new URLSearchParams(location.hash.slice(1));
        return unpack(params.get('p'),open(params));
      },url));
      await page.click('#play');
      await page.waitForSelector('[data-sounding="0"]',{timeout:10000});
      await page.click('#stop');
    }
    const data=await page.evaluate(async (url,takes,r)=>{
      const {Keyboard}=await import(url+'audio.js');
      const sr=44100,cut=r.seconds, frame=x=>Math.round(sr*x);
      async function render(take){
        const c=new OfflineAudioContext(2,frame(cut+1.8),sr);
        const k=new Keyboard(c);
        const notes=take.notes.filter(n=>n[1]<cut+1.8);
        await k.load(new Set(notes.map(n=>n[0])),notes.some(n=>n[3]));
        for(const n of notes)k.note(...n);
        const data=await c.startRendering();
        return [0,1].map(ch=>data.getChannelData(ch));
      }
      const [a,b]=await Promise.all(takes.map(render));
      function energy(from,to){
        let peak=0,total=0,ref=0;
        for(let ch=0;ch<2;ch++)for(let i=frame(from);i<frame(to);i++){
          const d=a[ch][i]-b[ch][i];
          peak=Math.max(peak,Math.abs(d));total+=d*d;ref+=(a[ch][i]**2+b[ch][i]**2)/2;
        }
        const db=x=>10*Math.log10(Math.max(1e-16,x));
        return {from,to,peak,dbfs:db(total/(2*(frame(to)-frame(from)))),relative:db(total/ref)};
      }
      const notes=takes.map(t=>t.notes.filter(n=>n[0]===r.note && n[2]>=cut-.01 && n[1]<cut+1.6));
      const again=notes.flat().find(n=>n[1]>cut);
      return {notes,before:energy(cut-.3,cut-.03),after:energy(cut,cut+.2),
              reattack:energy(again[1],again[1]+.16)};
    },url,takes,r);
    console.log(lag,data);
    assert.ok(data.before.peak<1e-5 && data.reattack.peak>.001);
    results.contrasts[lag]=data;
  }
  const probes=[
    ['bass-plain','bass-pince',2,.07,.53],
    ...['clause-major','clause-minor','gap-major','gap-minor'].map(id=>[id+'-stay',id+'-move',4,-.12,1.2]),
    ['reference-major','seventh-major',2,0,1.48],
    ['reference-minor','seventh-minor',2,0,1.48],
    ['held-up','held-down',5,0,.35],
    ...['crush','passing','alternate','redistribute'].map(id=>['sweep-plain',id,6,0,1]),
    ['harpsichord-near','harpsichord-thin',4,-.14,.44],
    ['harpsichord-shift','harpsichord-breath',4,-.14,.44],
    ['pulse-1','pulse-2',0,0,2.3],['pulse-2','pulse-3',0,0,2.3],
    ['pulse-3','pulse-1',0,0,2.3],
    ...(source.probes||[]),
  ];
  results.gestures=[];
  for(const [a,b,i,offset,span,instrument='harpsichord'] of probes) {
    const pair=[decoded[a],decoded[b]];
    assert.deepEqual(pair[0].bass,pair[1].bass);
    const start=pair[0].bass[i]+offset;
    const horizon=start-.02;
    const prefix=t=>t.notes.filter(n=>n[1]<horizon)
      .map(([m,on,off,rank])=>[m,on,Math.min(off,horizon),rank]);
    assert.deepEqual(prefix(pair[0]),prefix(pair[1]),a+' / '+b+' earlier actions');
    const levels=await page.evaluate(async (url,pair,start,span,instrument)=>{
      const {Keyboard}=await import(url+'audio.js');
      const sr=44100, end=Math.round(sr*(start+span));
      const channel=async t=>{
        const c=new OfflineAudioContext(2,end,sr);
        const k=new Keyboard(c,instrument);
        const notes=t.notes.filter(n=>n[1]<start+span);
        await k.load(new Set(notes.map(n=>n[0])),notes.some(n=>n[3]));
        for(const n of notes)k.note(...n);
        const data=await c.startRendering();
        return [0,1].map(ch=>data.getChannelData(ch));
      };
      // Fixed triplicates. Preserve every raw prefix peak, even when the
      // independent replay of the very same performance differs as much.
      const x=[], y=[];
      for(let i=0;i<3;i++){
        const [s,t]=await Promise.all(pair.map(channel));
        x.push(s);y.push(t);
      }
      const median=(u,v,w)=>Math.max(Math.min(u,v),Math.min(Math.max(u,v),w));
      const gate=Math.round(start*sr);
      let peak=0,pre=0,power=0,total=0,nullPeak=0,preFrame=-1;
      const rawPre=[0,0,0];
      for(let ch=0;ch<2;ch++)for(let k=0;k<end;k++){
        const a=median(x[0][ch][k],x[1][ch][k],x[2][ch][k]);
        const b=median(y[0][ch][k],y[1][ch][k],y[2][ch][k]),d=Math.abs(a-b);
        for(let r=0;r<3;r++){
          const s=x[r][ch][k],t=y[r][ch][k];
          nullPeak=Math.max(nullPeak,Math.abs(a-s),Math.abs(b-t));
          if(k<gate-Math.floor(sr*.02))rawPre[r]=Math.max(rawPre[r],Math.abs(s-t));
        }
        if(k<gate-Math.floor(sr*.02)){if(d>pre){pre=d;preFrame=k;}continue;}
        if(k<gate)continue;
        power+=d*d;total+=(a*a+b*b)/2;peak=Math.max(peak,d);
      }
      return {pre,peak,preFrame,rawPre,nullPeak,dbfs:10*Math.log10(power/2/(end-gate)),relative:10*Math.log10(power/total)};
    },url,pair,start,span,instrument);
    console.log(a,b,levels.peak,levels.pre,levels.nullPeak,levels.preFrame);
    assert.ok(levels.peak>.001 && levels.pre<1.e-5 && levels.peak>100*levels.nullPeak);
    results.gestures.push({a,b,start,span,...(instrument==='organ'?{instrument}:{}),...levels});
  }
  assert.deepEqual(errors,[]);
  await writeFile(resolve(report,'sound.json'),JSON.stringify(results,null,2)+'\n');
} finally {await browser.close();}
