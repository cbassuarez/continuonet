// Independent reproduction of the first 150 ms contrast on the frozen transfer.
import {readFile,writeFile} from 'node:fs/promises';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import {createRequire} from 'node:module';
import assert from 'node:assert/strict';
const dir=fileURLToPath(new URL('.',import.meta.url));
const root=resolve(dir,'../../..'),site=process.env.CONTINUONET_SITE||resolve(root,'../cbassuarez.github.io');
const pup=createRequire(resolve(site,'package.json'))('puppeteer-core');
const url='http://127.0.0.1:'+Number(process.argv[2]??8796)+'/labs/continuonet/';
const info=await (await fetch(url+'checkpoint.json')).json();
assert.equal(info.checkpoint,JSON.parse(await readFile(resolve(dir,'../routes.json'))).info.checkpoint);
const raw=await readFile(resolve(root,'local/round047/acoustic/external.json'));
const result={checkpoint:info.checkpoint,source:createHash('sha256').update(raw).digest('hex'),rows:[]};
const browser=await pup.launch({headless:true,executablePath:process.env.CHROME_PATH||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--mute-audio','--disable-background-networking']});
try{
  const page=await browser.newPage();
  await page.goto(url+'instrument.json');
  for(const {id,event,degree,shape,plain,request} of JSON.parse(raw)){
    assert.deepEqual(plain.bass,request.bass);
    const other=s=>s.notes.filter((n,i)=>!s.parts.includes(i)).sort((x,y)=>x[1]-y[1]||x[0]-y[0]);
    assert.deepEqual(other(plain),other(request));
    const [m,aux,back]=request.parts.map(j=>request.notes[j]);
    const next=request.notes[request.following];
    assert.deepEqual(next,plain.notes[plain.following]);
    assert.equal(next[1],plain.bass[event+1]);
    const attack=await page.evaluate(async({url,plain,request,start})=>{
      const {Keyboard}=await import(url+'audio.js');
      const sr=44100,a=Math.round(start*sr),b=Math.round((start+.15)*sr);
      async function mix(s,omit=false){
        const c=new OfflineAudioContext(2,b+sr,sr),board=new Keyboard(c);
        const notes=s.notes.filter((n,j)=>n[1]<start+.55&&(!omit||j!==s.following));
        await board.load(new Set(notes.map(n=>n[0])),notes.some(n=>n[3]));
        for(const note of notes)board.note(...note);
        const t=await c.startRendering();
        return [0,1].map(k=>t.getChannelData(k).slice(a,b));
      }
      const x=await mix(plain),y=await mix(request),u=await mix(plain,true),v=await mix(request,true),r=await mix(request);
      let moved=0,note=0,diff=0,power=0;
      for(let ch=0;ch<2;ch++)for(let i=0;i<b-a;i++){
        moved+=(x[ch][i]-y[ch][i])**2;
        note+=((x[ch][i]-u[ch][i])**2+(y[ch][i]-v[ch][i])**2)/2;
        power+=(x[ch][i]**2+y[ch][i]**2)/2;
        diff+=(r[ch][i]-y[ch][i])**2;
      }
      return {vsNext:10*Math.log10(moved/note),repeat:10*Math.log10(Math.max(1e-16,diff/power)),vsMix:10*Math.log10(moved/power)};
    },{url,plain,request,start:next[1]});
    assert.ok(Number.isFinite(attack.vsNext)&&attack.repeat< -80);
    result.rows.push({id,event,degree,shape,m:m[0],aux:aux[0],following:next[0],
      returnMs:(back[2]-back[1])*1000,gapMs:(next[1]-back[2])*1000,attack});
    console.log(id,attack);
  }
  await writeFile(resolve(dir,'external.json'),JSON.stringify(result,null,1)+'\n');
}finally{await browser.close()}
