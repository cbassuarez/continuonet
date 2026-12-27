// Independent rendered interventions. Only sample buffers are reused across contexts.
import assert from 'node:assert/strict';
import {resolve} from 'node:path';
import {createRequire} from 'node:module';
import {fileURLToPath} from 'node:url';
import {readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
const base=fileURLToPath(new URL('.',import.meta.url));
const root=resolve(base,'../..'),local=resolve(root,'local/round032');
const site=process.env.CONTINUONET_SITE||resolve(root,'../cbassuarez.github.io');
const driver=createRequire(resolve(site,'package.json'))('puppeteer-core');
const url='http://127.0.0.1:'+Number(process.argv[2]||8781)+'/labs/continuonet/';
const info=await (await fetch(url+'checkpoint.json')).json();
const panelBytes=await readFile(resolve(local,'panel/panel.json'));
const panel=JSON.parse(panelBytes);
const sha=data=>createHash('sha256').update(data).digest('hex');
assert.equal(info.checkpoint,panel.checkpoint);
assert.ok(panel.cases.length>0&&new Set(panel.cases.map(v=>v.id)).size===panel.cases.length);
const summary={session:info.session,checkpoint:info.checkpoint,rate:44100,panel:sha(panelBytes),
  plan:sha(await readFile(resolve(base,'PLAN.md'))),script:sha(await readFile(fileURLToPath(import.meta.url))),
  player:sha(await (await fetch(url+'audio.js')).text()),measurements:[]};
const browser=await driver.launch({headless:true,executablePath:process.env.CHROME_PATH||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--mute-audio','--disable-background-networking']});
try {
  const page=await browser.newPage();
  const errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.goto(url+'instrument.json');
  await page.evaluate(async (url,sr)=>{
    const {Keyboard}=await import(url+'audio.js');
    const cache=new Map();
    window.trial=async ({turn,plain,options,event})=>{
      const arrival=turn.bass[event+1],a=Math.round(arrival*sr),end=Math.round((arrival+.18)*sr);
      const filter=1-Math.exp(-2*Math.PI*300/sr);
      const render=async notes=>{
        const c=new OfflineAudioContext(2,end,sr),board=new Keyboard(c,'harpsichord');
        board.buffers=cache;
        const played=notes.filter(n=>n[1]<arrival+.18);
        await board.load(new Set(played.map(n=>n[0])),played.some(n=>n[3]));
        for(const n of played)board.note(...n);
        const raw=await c.startRendering();
        return [0,1].map(ch=>raw.getChannelData(ch));
      };
      const remaining=t=>t.notes.filter((_,i)=>!t.left.includes(i));
      const leftOut=remaining(turn);
      if(JSON.stringify(leftOut)!==JSON.stringify(remaining(plain)))throw Error('nuisance changed');
      const noNext=turn.notes.filter((_,i)=>!turn.left.includes(i)&&i!==turn.next);
      if(noNext.length!==leftOut.length-1||Math.abs(turn.notes[turn.next][1]-arrival)>.0001)
        throw Error('missing next bass');
      const next=await render(leftOut),neither=await render(noNext);
      function energy(x,y){
        let wide=0,low=0;
        for(let ch=0;ch<2;ch++){
          let lp=0;
          for(let i=0;i<end;i++){
            const v=x[ch][i]-y[ch][i];
            lp+=filter*(v-lp);
            if(i>=a){wide+=v*v; low+=lp*lp;}
          }
        }
        return [wide,low];
      }
      const ref=energy(next,neither);
      if(ref.some(v=>!(v>0)))throw Error('silent reference');
      function db(x,y=next){
        return energy(x,y).map((v,i)=>10*Math.log10(Math.max(1e-16,v/ref[i])));
      }
      const baseline=await render(turn.notes);
      const metrics={plain:db(await render(plain.notes)),0:db(baseline)};
      for(const candidate of options)if(candidate.ok&&candidate.ms!==0){
        const notes=structuredClone(turn.notes);
        const key=notes[turn.left[2]];
        if(Math.abs((key[2]-candidate.end)*1000-candidate.ms)>1.5)throw Error('release clock');
        key[2]=candidate.end;
        metrics[candidate.ms]=db(await render(notes));
      }
      const replay=db(await render(turn.notes),baseline);
      return {metrics,replay,referenceRMS:ref.map(v=>Math.sqrt(v/(2*(end-a))))};
    };
  },url,summary.rate);
  for(const c of panel.cases){
    assert.equal(c.turn.left.length,3);
    assert.equal(c.plain.left.length,1);
    const record=await page.evaluate(c=>trial(c),c);
    assert.equal(Object.keys(record.metrics).length,1+c.options.filter(t=>t.ok).length);
    assert.ok(record.replay.every(v=>Number.isFinite(v)&&v< -50));
    summary.measurements.push({id:c.id,...record});
    console.log(summary.measurements.length,c.id,record.metrics[0],record.replay);
    await writeFile(resolve(local,'render-progress.json'),JSON.stringify(summary));
  }
  assert.deepEqual(errors,[]);
  await writeFile(resolve(base,'render.json'),JSON.stringify(summary,null,1)+'\n');
}finally{await browser.close();}
