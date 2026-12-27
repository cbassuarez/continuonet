// Listen to the residual caused by the only changed voice in the complete stereo mix.
// Neither identical schedules after a turn nor this signal ratio measures human clarity.
import {readFile,writeFile} from 'node:fs/promises';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {createRequire} from 'node:module';
import assert from 'node:assert/strict';
const here=fileURLToPath(new URL('.',import.meta.url)),root=resolve(here,'../..');
const site=process.env.CONTINUONET_SITE||resolve(root,'../cbassuarez.github.io');
const pup=createRequire(resolve(site,'package.json'))('puppeteer-core');
const origin='http://127.0.0.1:'+Number(process.argv[2]||8781),url=origin+'/labs/continuonet/';
const info=await (await fetch(url+'checkpoint.json')).json();
const book=JSON.parse(await readFile(resolve(here,'takes.json')));
assert.equal(info.checkpoint,book.checkpoint);
const summary={session:info.session,checkpoint:info.checkpoint,sr:44100,pairs:{}};
const browser=await pup.launch({headless:true,executablePath:process.env.CHROME_PATH||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--mute-audio','--disable-background-networking']});
try{
  const page=await browser.newPage();
  const errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.goto(url+'instrument.json');
  for(const pair of book.bassPairs){
    const hashes=[];
    for(const id of pair.ids){
      const res=await fetch(origin+'/listen/'+id,{redirect:'manual'});
      assert.equal(res.status,302);
      hashes.push(res.headers.get('location').split('#')[1]);
    }
    const result=await page.evaluate(async (url,hashes,sr)=>{
      const {open}=await import(url+'address.js');
      const {unpack}=await import(url+'take.js');
      const {Keyboard}=await import(url+'audio.js');
      const takes=hashes.map(hash=>{
        const p=new URLSearchParams(hash);
        return unpack(p.get('p'),open(p));
      });
      const frame=x=>Math.round(sr*x);
      const [,,at,approach,arrival]=takes[0].bass;
      const comparable=take=>take.notes.filter(([m,t])=>!(t>=at&&t<approach&&m<=51));
      if(JSON.stringify(comparable(takes[0]))!==JSON.stringify(comparable(takes[1]))||
        JSON.stringify(takes[0].bass)!==JSON.stringify(takes[1].bass))throw Error('changed control');
      async function render(t){
        const c=new OfflineAudioContext(2,frame(t.length),sr);
        const board=new Keyboard(c,'harpsichord');
        await board.load(new Set(t.notes.map(n=>n[0])),t.notes.some(n=>n[3]));
        for(const n of t.notes)board.note(...n);
        const b=await c.startRendering();
        return [0,1].map(i=>b.getChannelData(i));
      }
      const x=await render(takes[0]),y=await render(takes[1]),yy=await render(takes[1]),xx=await render(takes[0]);
      function measure(from,to){
        let ref=0,diff=0,same=0,peak=0;
        for(let ch=0;ch<2;ch++)for(let i=frame(from);i<frame(to);i++){
          const d=x[ch][i]-y[ch][i];
          ref+=(x[ch][i]**2+y[ch][i]**2)/2;
          diff+=d*d;
          peak=Math.max(peak,Math.abs(d));
          same+=((x[ch][i]-xx[ch][i])**2+(y[ch][i]-yy[ch][i])**2)/2;
        }
        const db=v=>10*Math.log10(Math.max(v/ref,1e-16));
        return {from,to,peak,relative_dB:db(diff),replay_dB:db(same)};
      }
      // Same windows on every take. Preserve the whole preceding decay.
      const section={before:measure(0,at+.04),neighbor:measure(at+.09,at+.17),
        return:measure(at+.17,at+.37),approach:measure(approach,approach+.2),
        late:measure(approach+.5,approach+1),arrival:measure(arrival,arrival+.2)};
      const t=arrival+.14,n=frame(.48);
      function band(a,hz){
        let best=0;
        for(let f=hz-6;f<=hz+6;f++){
          let sum=0;
          for(const ch of a){
            let re=0,im=0;
            for(let j=0;j<n;j++){
              const k=ch[frame(t)+j]*(.5-.5*Math.cos(2*Math.PI*j/(n-1)));
              re+=k*Math.cos(2*Math.PI*f*j/sr); im+=k*Math.sin(2*Math.PI*f*j/sr);
            }
            sum+=re*re+im*im;
          }
          best=Math.max(sum,best);
        }
        return best;
      }
      return {section,unchanged:comparable(takes[0]).length,
        B_minus_Bb_dB:[x,y].map(a=>10*Math.log10(band(a,464)/band(a,444)))};
    },url,hashes,summary.sr);
    console.log(pair.quality,result);
    assert.equal(result.unchanged,pair.untouched);
    assert.ok(result.section.before.peak<1e-5);
    assert.ok(result.section.neighbor.peak>.001&&result.section.return.peak>.001);
    assert.ok(result.B_minus_Bb_dB.every(v=>pair.quality==='major'?v>0:v<0));
    summary.pairs[pair.quality]=result;
  }
  assert.deepEqual(errors,[]);
  await writeFile(resolve(here,'tails.json'),JSON.stringify(summary,null,2)+'\n');
}finally{await browser.close();}
