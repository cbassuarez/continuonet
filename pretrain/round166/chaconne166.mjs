// User-supplied figured bass exercises. Regression only, never a training or selection bank.
import {fileURLToPath} from 'node:url';
import {resolve} from 'node:path';
import {writeFile,rename} from 'node:fs/promises';
import {createRequire} from 'node:module';
import assert from 'node:assert/strict';
const root=fileURLToPath(new URL('../../',import.meta.url));
const site=process.env.CONTINUONET_SITE||resolve(root,'../cbassuarez.github.io');
const puppeteer=createRequire(resolve(site,'package.json'))('puppeteer-core');
const port=Number(process.argv[2]||8845);
const lab='http://127.0.0.1:'+port+'/labs/continuonet/';
const cases={chaconne:'#k=Dm&m=3%2F4&n=0&s=531607&b=D3*3+%7C+G2*3+%7C+C3*3+%7C+F2*3+%7C+Bb2*3+%7C+G2*3+%7C+A2%3A%23*3+%7C+D2*3&i=harpsichord&q=104&g=chaconne&e=1&t=inegal',passacaille:'#k=Dm&m=3%2F2&n=0&s=531607&b=D3*6+%7C+C%233%3A6*6+%7C+C3%3A6*6+%7C+B2%3A6*6+%7C+Bb2%3A6*6+%7C+A2%3A4-%23*6&f=D3*6&i=harpsichord&g=passacaille&e=1&t=inegal'};
const study=process.argv[4]||'chaconne';
assert.ok(Object.hasOwn(cases,study));
const address=lab+cases[study];
const info=await (await fetch(lab+'checkpoint.json')).json();
const browser=await puppeteer.launch({executablePath:process.env.CHROME_PATH||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  headless:true,args:['--mute-audio','--disable-background-networking']});
const count=Number(process.argv[3]||5);
const path=resolve(root,'local/round166/'+study+'-'+port+'.json');
try{
 const page=await browser.newPage();
 const errors=[];
 page.on('pageerror',err=>errors.push(String(err)));
 await page.evaluateOnNewDocument(()=>{
   const post=Worker.prototype.postMessage;
   window.jobs=[]; window.replies=[];
   const tracked=new WeakSet();
   Worker.prototype.postMessage=function(job,...args){
     if(job.kind==='realize'){
       window.jobs.push(structuredClone(job.config));
       if(!tracked.has(this)){
         tracked.add(this);
         this.addEventListener('message',({data})=>{
           if(data.result)window.replies.push(structuredClone(data.result));
         });
       }
     }
     return post.call(this,job,...args);
   };
 });
 await page.goto(address,{timeout:90000});
 await page.waitForFunction(()=>!document.documentElement.classList.contains('loading'),{timeout:75000});
 await page.evaluate(async()=>{
   const {Performance,Keyboard}=await import('./audio.js');
   const note=Keyboard.prototype.note,add=Performance.prototype.add;
   window.keys=[];window.hits=[];
   Performance.prototype.add=function(r,...args){
     window.anchor=this.start;
     window.hits.push({seed:r.seed,sha256:r.sha256,count:r.notes.length});
     return add.call(this,r,...args);
   };
   Keyboard.prototype.note=function(m,a,b,rank,...args){
     window.keys.push([m,a-window.anchor,b-window.anchor,rank]);
     return note.call(this,m,a,b,rank,...args);
   };
 });
 await page.click('#play');
 for(let i=1;i<=count;i++){
   await page.waitForFunction(n=>window.hits.length>=n,{timeout:90000},i);
   const data=await page.evaluate(()=>({jobs,replies,hits,keys,url:location.href}));
   await writeFile(path+'.tmp',JSON.stringify({info,address,...data,errors}));
   await rename(path+'.tmp',path);
   console.log(i,data.hits.at(-1),data.keys.length);
 }
 await page.click('#stop');
 await page.close();
 assert.equal(errors.length,0);
}finally{await browser.close()}
// All writes are awaited and the dedicated browser has closed.
process.exit(0);
