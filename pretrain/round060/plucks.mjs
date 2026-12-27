// Sound each key alone through the development site's sampler. Return attack timing only.
import {createRequire} from 'node:module';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
import {readFile,writeFile} from 'node:fs/promises';
const dir=fileURLToPath(new URL('.',import.meta.url));
const site=process.env.CONTINUONET_SITE || resolve(dir,'../../../cbassuarez.github.io');
const driver=createRequire(resolve(site,'package.json'))('puppeteer-core');
const lab='http://127.0.0.1:'+Number(process.argv[2]??8808)+'/labs/continuonet/';
const info=await (await fetch(lab+'checkpoint.json')).json();
const spec=JSON.parse(await readFile(resolve(dir,'candidate.json')));
assert.equal(info.checkpoint,spec.checkpoint);
const local=resolve(dir,'../../local/round060');
const samples={};
for(const [name,player] of [['earlier','player-eb77261b36e2'],['current',spec.source]]){
  const bank=JSON.parse(await readFile(resolve(local,'takes-'+player,'source.json')));
  const take=bank.takes['source-r060-wave'].take;
  samples[name]=take.notes.filter(([m,t])=>m>50&&t<take.bass[3]);
}
const browser=await driver.launch({headless:true,executablePath:process.env.CHROME_PATH||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',args:['--mute-audio','--disable-background-networking']});
try{
  const page=await browser.newPage();
  await page.goto(lab+'instrument.json');
  const report=await page.evaluate(async({lab,samples})=>{
    const {Keyboard}=await import(lab+'audio.js');
    const lags={};
    const id=([m,a,b,o])=>m+'/'+Number(!!o);
    for(const row of Object.values(samples).flat()){
      if(id(row) in lags)continue;
      const [m,a,b,o]=row;
      const sr=44100;
      const ctx=new OfflineAudioContext(2,Math.round(sr*.45),sr);
      const kb=new Keyboard(ctx,'harpsichord');
      await kb.load(new Set([m]),!!o);
      kb.note(m,.05,.3,o);
      const data=await ctx.startRendering();
      const x=data.getChannelData(0),y=data.getChannelData(1);
      const energy=Array.from({length:100},(_,j)=>{
        let f=0;
        for(let k=Math.round((50+j)*sr/1000);k<Math.round((51+j)*sr/1000);k++){
          f+=(x[k]-x[k-1])**2+(y[k]-y[k-1])**2;
        }
        return f;
      });
      // Leading edge and largest burst of high-frequency energy in the initial 60 ms.
      const peak=Math.max(...energy.slice(0,60));
      if(!(peak>0))throw Error('silent key');
      lags[id(row)]={edge:energy.findIndex(e=>e>.1*peak),burst:energy.indexOf(peak)};
    }
    const output={};
    for(const [name,rows] of Object.entries(samples)){
      output[name]={n:rows.length};
      for(const method of ['clock','edge','burst']){
        const times=rows.map(row=>1000*row[1]+(method==='clock'?0:lags[id(row)][method]));
        const gaps=times.slice(1).map((t,i)=>t-times[i]).sort((a,b)=>a-b);
        const k=(gaps.length-1)/2;
        output[name][method]=[gaps[0],(gaps[Math.floor(k)]+gaps[Math.ceil(k)])/2,gaps.at(-1)];
      }
    }
    return {lags,output};
  },{lab,samples});
  console.log(report.output);
  await writeFile(resolve(dir,'plucks.json'),JSON.stringify({checkpoint:info.checkpoint,...report},null,1)+'\n');
}finally{await browser.close()}
