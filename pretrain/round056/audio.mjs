// Identical sampler gains, short windows from the real keyboard, with the full acoustic lead-in.
import {createRequire} from 'node:module';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
import {readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
const here=fileURLToPath(new URL('.',import.meta.url));
const root=resolve(here,'../..');
const site=process.env.CONTINUONET_SITE || resolve(root,'../cbassuarez.github.io');
const pup=createRequire(resolve(site,'package.json'))('puppeteer-core');
const target='round056';
const dest=resolve(here,'..',target),local=resolve(root,'local',target);
const book=JSON.parse(await readFile(resolve(local,'links.json')));
const url='http://127.0.0.1:'+Number(process.argv[2]??8805)+'/labs/continuonet/';
const info=await (await fetch(url+'checkpoint.json')).json();
assert.equal(info.checkpoint,book.checkpoint);
const study=JSON.parse(await readFile(resolve(dest,'takes.json')));
const browser=await pup.launch({headless:true,executablePath:process.env.CHROME_PATH||
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    args:['--mute-audio','--disable-background-networking']});
const sr=44100;
const record={checkpoint:info.checkpoint,sr,windows:[],files:{}};
const seconds=x=>Math.round(x*1000/sr)/1000;
function silence(dt){return Buffer.alloc(Math.round(dt*sr)*4)}
async function save(name,chunks){
  const body=Buffer.concat(chunks),header=Buffer.alloc(44);
  header.write('RIFF');header.writeUInt32LE(body.length+36,4);header.write('WAVEfmt ',8);
  header.writeUInt32LE(16,16);header.writeUInt16LE(1,20);header.writeUInt16LE(2,22);
  header.writeUInt32LE(sr,24);header.writeUInt32LE(sr*4,28);header.writeUInt16LE(4,32);
  header.writeUInt16LE(16,34);header.write('data',36);header.writeUInt32LE(body.length,40);
  const raw=Buffer.concat([header,body]);
  record.files[name]={duration:seconds(body.length/4),sha256:createHash('sha256').update(raw).digest('hex')};
  await writeFile(resolve(local,name+'.wav'),raw);
}
try{
  const page=await browser.newPage();
  await page.goto(url+'instrument.json');
  const clips=[];
  for (const id of ['return-r056-fixed-three','return-r056-fixed-two']){
    const src=book.takes[id];
    assert.equal(study.fragments[id],src);
    const r=await page.evaluate(async({src,sr,url})=>{
      const [{open},{unpack},{Keyboard}]=await Promise.all(['address','take','audio'].map(n=>import(url+n+'.js')));
      const p=new URLSearchParams(src),take=unpack(p.get('p'),open(p));
      // One complete four-bar statement. Fade only the last 100 ms.
      const duration=take.bass[6],ctx=new OfflineAudioContext(2,Math.round(duration*sr),sr);
      const keys=new Keyboard(ctx,'harpsichord');
      const notes=take.notes.filter(n=>n[1]<duration);
      await keys.load(new Set(notes.map(n=>n[0])),notes.some(n=>n[3]));
      for(const [m,x,y,rank] of notes)keys.note(m,x,y,rank);
      const sound=await ctx.startRendering(),frames=sound.length,pcm=new Int16Array(2*frames);
      let peak=0,energy=0;
      for(let ch=0;ch<2;ch++){
        const a=sound.getChannelData(ch);
        for(let i=0;i<frames;i++){
          const v=a[i]*Math.min(1,(frames-i-1)/(sr*.1));
          peak=Math.max(peak,Math.abs(v));energy+=v*v;
          pcm[2*i+ch]=Math.round(v*32767);
        }
      }
      let raw='';
      const bytes=new Uint8Array(pcm.buffer);
      for(let i=0;i<bytes.length;i+=8192)raw+=String.fromCharCode(...bytes.subarray(i,i+8192));
      return {peak,rms:Math.sqrt(energy/(2*frames)),notes:notes.length,duration,bass:take.bass.slice(0,7),pcm:btoa(raw)};
    },{src,sr,url});
    const {pcm,...metrics}=r;
    assert.ok(r.peak<1&&r.rms>.001);
    clips.push(Buffer.from(pcm,'base64'));
    record.windows.push({id,...metrics});
  }
  assert.deepEqual(record.windows[0].bass,record.windows[1].bass);
  const [x,y]=clips;
  assert.equal(x.length,y.length);
  function rms(a,b){
    const i=Math.round(a*sr)*4,end=Math.round(b*sr)*4;
    let s=0;
    for(let k=i;k<end;k+=2)s+=((x.readInt16LE(k)-y.readInt16LE(k))/32767)**2;
    return Math.sqrt(2*s/(end-i));
  }
  record.delta={opening:rms(0,2.2),approach:rms(3.9,4.5),thirdBar:rms(4.5,6.75),lastBar:rms(6.75,8.89)};
  console.log(record.delta);
  assert.ok(record.delta.opening<.001 && record.delta.approach>.001 && record.delta.thirdBar>.001);
  await save('continuonet-meter',[x,silence(.65),y]);
  // The second contrast fixes 6/8 and changes only the predictor. Rebuild the
  // two-bar window after rendering the complete lead-in at its measured clock.
  const diagnostics=JSON.parse(await readFile(resolve(dest,'accent/results.json')));
  const {seed,bar,groups}=diagnostics.weights.first;
  const rows={};
  for(const arm of ['grid','candidate']){
    const results=JSON.parse(await readFile(resolve(local,'pairs-'+arm+'.json')));
    const r=results.find(x=>x.seed===seed&&x.instrument==='harpsichord'&&x.meter==='6/8');
    assert.ok(r.judged==='accepted'&&r.clock.every(c=>c[1]===750000));
    assert.equal(r.registration,createHash('sha256').update('{"from_event": 0, "rank": "8"}').digest('hex'));
    rows[arm]=r;
  }
  assert.deepEqual(rows.grid.score,rows.candidate.score);
  assert.deepEqual(rows.grid.clock,rows.candidate.clock);
  assert.deepEqual(rows.grid.notes.filter(n=>n[3]===0).map(([t,u,m])=>[t,m]),
                   rows.candidate.notes.filter(n=>n[3]===0).map(([t,u,m])=>[t,m]));
  const start=(bar-1)*2.25,end=(bar+1)*2.25;
  const parts=[];
  for(const arm of ['grid','candidate']){
    const result=await page.evaluate(async({url,ns,sr,start,end})=>{
      const {Keyboard}=await import(url+'audio.js');
      const ctx=new OfflineAudioContext(2,Math.round(end*sr),sr);
      const board=new Keyboard(ctx,'harpsichord'),sec=t=>t*.75/960;
      const notes=ns.filter(n=>sec(n[0])<end);
      await board.load(new Set(notes.map(n=>n[2])),false);
      for(const [a,b,m] of notes)board.note(m,sec(a),sec(b),false);
      const data=await ctx.startRendering(),begin=Math.round(start*sr),frames=data.length-begin;
      const pcm=new Int16Array(frames*2);
      let peak=0;
      for(let ch=0;ch<2;ch++){
        const wave=data.getChannelData(ch);
        for(let i=0;i<frames;i++){
          const v=wave[i+begin]*Math.min(1,i/(sr*.012),(frames-i-1)/(sr*.08));
          peak=Math.max(peak,Math.abs(v));
          pcm[2*i+ch]=Math.round(32767*v);
        }
      }
      let raw='';
      const b=new Uint8Array(pcm.buffer);
      for(let i=0;i<b.length;i+=8192)raw+=String.fromCharCode(...b.subarray(i,i+8192));
      return {pcm:btoa(raw),peak};
    },{url,ns:rows[arm].notes,sr,start,end});
    assert.ok(result.peak>.01 && result.peak<1);
    parts.push(Buffer.from(result.pcm,'base64'));
  }
  const [a,b]=parts;
  let energy=0;
  for(let i=a.length/2;i<a.length;i+=2)energy+=((a.readInt16LE(i)-b.readInt16LE(i))/32767)**2;
  const delta=Math.sqrt(energy*4/a.length);
  assert.ok(a.length===b.length && delta>.001);
  record.weights={seed,bar:bar+1,groups,start,end,delta,order:['grid','candidate']};
  await save('continuonet-compound',[a,silence(.65),b]);
  console.log(record.weights);
  await writeFile(resolve(dest,'audio.json'),JSON.stringify(record,null,1)+'\n');
}finally{await browser.close();}
