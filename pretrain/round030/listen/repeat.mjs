// Audit one discrepancy in the inherited panel. The original reports stay immutable.
// Reuse a complete original pass for all other tests. No replacement of individual samples.
import assert from 'node:assert/strict';
import {readFile,writeFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
const directory=process.argv[3]?resolve(process.argv[3]):fileURLToPath(new URL('../',import.meta.url));
const site=process.env.CONTINUONET_SITE||resolve(directory,'../../../cbassuarez.github.io');
const pup=createRequire(resolve(site,'package.json'))('puppeteer-core');
const load=async name=>JSON.parse(await readFile(resolve(directory,name+'.json')));
const save=(name,obj)=>writeFile(resolve(directory,name+'.json'),JSON.stringify(obj,null,2)+'\n');
const [source,...panels]=await Promise.all((process.argv[3]?['takes','noise']:['takes','first-sampler','noise']).map(load));
const two=panels.at(-1);
const origin='http://127.0.0.1:'+Number(process.argv[2]||8780);
const url=origin+'/labs/continuonet/';
const info=await (await fetch(url+'checkpoint.json')).json();
const names=['history-pulse-short','history-pulse-full'];
const isPulse=r=>r.a===names[0]&&r.b===names[1];
const pass=r=>r.peak>.001&&r.pre<1e-5&&r.peak>100*r.nullPeak;
const {start,span}=two.gestures.find(isPulse);
assert.equal(info.checkpoint,source.checkpoint);
for(const panel of panels){
  assert.equal(panel.checkpoint,source.checkpoint);
  assert.deepEqual(panel.codec.sort(),Object.keys(source.cases).sort());
  assert.equal(panel.gestures.length,20+source.probes.length);
  assert.ok(panel.gestures.every(r=>isPulse(r)||pass(r)));
  assert.equal(panel.gestures.filter(isPulse).length,1);
  for(const {naturalMinusFlatDb:q} of panel.gestures)if(q)assert.ok(q[0]>0&&q[1]<0);
  const pulse=panel.gestures.find(isPulse);
  assert.equal(pulse.start,start);assert.equal(pulse.span,span);
}
const browser=await pup.launch({headless:true,executablePath:process.env.CHROME_PATH ||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--mute-audio','--disable-background-networking']});
try {
  const page=await browser.newPage();
  const errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.goto(url+'instrument.json');
  const pair=[];
  for(const name of names){
    const target=await fetch(origin+'/listen/'+name,{redirect:'manual'});
    assert.equal(target.status,302);
    const take=await page.evaluate(async (url,hash)=>{
      const {open}=await import(url+'address.js');
      const {unpack}=await import(url+'take.js');
      const params=new URLSearchParams(hash);
      return unpack(params.get('p'),open(params));
    },url,target.headers.get('location').split('#')[1]);
    assert.equal(take.notes.length,source.cases[name].contacts);
    assert.equal(take.bass.length,source.cases[name].events);
    pair.push(take);
  }
  const prefix=t=>t.notes.filter(n=>n[1]<start-.02)
    .map(([m,on,off,rank])=>[m,on,Math.min(off,start-.02),rank]);
  assert.deepEqual(pair[0].bass,pair[1].bass);
  assert.deepEqual(prefix(pair[0]),prefix(pair[1]));
  const schedule='ABBABAAB'.repeat(4);
  const audit=await page.evaluate(async (url,pair,start,span,schedule)=>{
    const {Keyboard}=await import(url+'audio.js');
    const sr=44100, end=Math.round(sr*(start+span)),gate=Math.round(start*sr);
    const cut=gate-Math.floor(sr*.02),samples={A:[],B:[]};
    for(const label of schedule){
      const ctx=new OfflineAudioContext(2,end,sr);
      const board=new Keyboard(ctx,'harpsichord');
      const notes=pair[label==='A'?0:1].notes.filter(n=>n[1]<start+span);
      await board.load(new Set(notes.map(n=>n[0])),notes.some(n=>n[3]));
      for(const n of notes)board.note(...n);
      const buf=await ctx.startRendering();
      samples[label].push([buf.getChannelData(0),buf.getChannelData(1)]);
    }
    const {A:x,B:y}=samples,N=x.length;
    const buffer=new Float64Array(N);
    function median(u,ch,k){
      for(let i=0;i<N;i++)buffer[i]=u[i][ch][k];
      buffer.sort();
      return .5*(buffer[N/2-1]+buffer[N/2]);
    }
    let pre=0,preFrame=-1,peak=0,nullPeak=0,power=0,total=0;
    const rawPre=Array(N).fill(0),sameA=Array(N-1).fill(0),sameB=Array(N-1).fill(0);
    for(let ch=0;ch<2;ch++)for(let k=0;k<end;k++){
      const a=median(x,ch,k),b=median(y,ch,k),d=Math.abs(a-b);
      for(let r=0;r<N;r++){
        const s=x[r][ch][k],t=y[r][ch][k];
        nullPeak=Math.max(nullPeak,Math.abs(a-s),Math.abs(b-t));
        if(k<cut){
          rawPre[r]=Math.max(rawPre[r],Math.abs(s-t));
          if(r){
            sameA[r-1]=Math.max(sameA[r-1],Math.abs(s-x[r-1][ch][k]));
            sameB[r-1]=Math.max(sameB[r-1],Math.abs(t-y[r-1][ch][k]));
          }
        }
      }
      if(k<cut&&d>pre){pre=d;preFrame=k;}
      if(k<gate)continue;
      power+=d*d;total+=(a*a+b*b)/2;peak=Math.max(peak,d);
    }
    return {sr,cut,gate,pre,peak,preFrame,rawPre,sameA,sameB,nullPeak,
      dbfs:10*Math.log10(power/2/(end-gate)),relative:10*Math.log10(power/total)};
  },url,pair,start,span,schedule);
  assert.deepEqual(errors,[]);
  const pulse={a:names[0],b:names[1],start,span,...audit};
  const retest={checkpoint:info.checkpoint,session:info.session,browser:await browser.version(),
    schedule,prefixContacts:prefix(pair[0]).length,
    prefixSHA256:createHash('sha256').update(JSON.stringify(prefix(pair[0]))).digest('hex'),
    original:panels.map(p=>p.gestures.find(isPulse)),pulse,passed:pass(pulse)};
  console.log(retest);
  await save('listen/repeat',retest);
  assert.ok(retest.passed);
  await save('sound',{...two,method:'noise.json serial triplicates with history-pulse audited separately in listen/repeat.json',
    retest,gestures:two.gestures.map(r=>isPulse(r)?pulse:r)});
} finally {await browser.close();}
