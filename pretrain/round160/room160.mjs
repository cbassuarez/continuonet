// Sonorities and their complete mixture on the same installed keyboard.
// Each rendering starts a fresh room. Only decoded sample buffers are shared.
import {createRequire} from 'node:module';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
const root=resolve(fileURLToPath(new URL('.',import.meta.url)),'../..');
const [version='160',arm='first',port='8843',limit]=process.argv.slice(2);
const local=resolve(root,'local/round'+version), site=resolve(root,'../cbassuarez.github.io');
const api='http://127.0.0.1:'+Number(port)+'/labs/continuonet/';
const pup=createRequire(resolve(site,'package.json'))('puppeteer-core');
const samples=JSON.parse(await readFile(resolve(local,'room-'+arm+'.json')));
const meter=JSON.parse(await readFile(resolve(root,'pretrain/round116/decay.json')));
const hash=async path=>createHash('sha256').update(new Uint8Array(await (await fetch(api+path)).arrayBuffer())).digest('hex');
assert.equal(await hash('audio.js'),meter.keyboard);
assert.equal(await hash('instrument.json'),meter.site);
const info=await(await fetch(api+'checkpoint.json')).json();
const browser=await pup.launch({headless:true,executablePath:process.env.CHROME_PATH||
 '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',args:['--mute-audio','--disable-background-networking']});
try {
 const page=await browser.newPage();
 await page.goto(api+'instrument.json');
 const audit={archive:samples.archive,stimuli:samples.stimuli,source:info.checkpoint,engine:meter.keyboard,
  instrument:meter.site,rate:44100,rows:{}};
 let index=0;
 for(const [id,r] of Object.entries(samples.rows)){
  const out=await page.evaluate(async({api,r,sr})=>{
   const {Keyboard}=await import(api+'audio.js');
   const origin=Math.max(0,Math.floor(Math.min(r.s-2.5,...r.before.map(n=>n[1]))*sr)/sr);
   const first=r.s-origin,stop=r.e-origin;
   const duration=stop+.25;
   const memo=window.reused??=new Map();
   const render=async(notes,role)=>{
    const ctx=new OfflineAudioContext(2,Math.ceil(duration*sr),sr);
    const keyboard=new Keyboard(ctx,'harpsichord');
    keyboard.buffers=memo;
    if(window.keyTable)keyboard.map=window.keyTable;
    const used=notes.filter(([m,t,u,k,h])=>role===null||
       (role==='low'?m===r.bass&&h==='L':m%12===role));
    await keyboard.load(new Set(used.map(n=>n[0])),used.some(n=>n[3]));
    window.keyTable=keyboard.map;
    for(const [m,t,u,k]of used)keyboard.note(m,t-origin,u-origin,k);
    const sound=await ctx.startRendering();
    return [sound.getChannelData(0),sound.getChannelData(1)];
   };
   const stamps=[];
   for(let j=0;first+j*.025+.100<stop;j++)stamps.push([first+j*.025+.05,
      Math.round(sr*(first+j*.025))]);
   const levels=channels=>stamps.map(([s,x])=>{
     let power=0;
     for(let i=x;i<x+4410;i++)power+=channels[0][i]**2+channels[1][i]**2;
     return 10*Math.log10(Math.max(1e-15,power/8820));
   });
   const lo=levels(await render(r.before,'low'));
   const a=await render(r.before,null),b=await render(r.after,null);
   let diff=0,peak=0,ref=0,frames=0;
   for(let k=0;k<2;k++){
    for(let i=Math.round(first*sr);i<Math.round(stop*sr);i++){
     peak=Math.max(peak,Math.abs(a[k][i]),Math.abs(b[k][i]));
     ref+=a[k][i]**2;
     diff+=(b[k][i]-a[k][i])**2;
     frames++;
    }
   }
   const roles=[];
   for(const pc of r.roles){
    const prior=levels(await render(r.before,pc));
    const after=r.changes.some(([m])=>m%12===pc)?levels(await render(r.after,pc)):prior;
    roles.push([prior,after]);
   }
   const counts=(arm,d)=>{
    const [roots,thirds,fifths]=roles.map(x=>x[arm]);
    const z={active:0,both:0,thirdWeak:0,fifthWeak:0,overRoot:0,overLow:0,lowActive:0,dominant:0,triple:0};
    for(let i=0;i<stamps.length;i++){
     const [x,y,w,l]=[roots[i],thirds[i],fifths[i],lo[i]];
     if(l>-55)z.lowActive+=25;
     if(w>-55&&l>-55&&w>l+d)z.overLow+=25;
     if(w>-55&&w>x+d)z.overRoot+=25;
     if(w>-55&&w>Math.max(x,y)+d)z.dominant+=25;
     const top=Math.max(x,y,w);
     if(top<=-55)continue;
     z.active+=25;
     if(y<top-d)z.thirdWeak+=25;
     if(w<top-d)z.fifthWeak+=25;
     if(Math.min(y,w)>=top-d)z.both+=25;
     if(Math.min(x,y,w)>=top-d)z.triple+=25;
    }
    return z;
   };
   return {before:counts(0,12),after:counts(1,12),variants:[8,16].map(d=>[counts(0,d),counts(1,d)]),
         changed:r.changes.length,peak,rms:Math.sqrt(diff/frames),relative:Math.sqrt(diff/ref),duration:stop-first};
  },{api,r,sr:audit.rate});
  assert.ok(out.peak<1&&out.peak>.01&&out.before.active>0&&out.before.lowActive>0,id);
  assert.ok(out.rms>1e-7,id+' not heard');
  audit.rows[id]=out;
  index++;
  if(index%15===0||index===1)console.log(id,index,out.rms,out.after.both-out.before.both);
  if(limit&&index>=Number(limit))break;
 }
 const path=resolve(local,'render-'+arm+(limit?'-test':'')+'.json');
 await writeFile(path,JSON.stringify(audit)+'\n');
 console.log(index,path);
}finally{await browser.close()}
