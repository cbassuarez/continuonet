// Reopen the archived, unfigured five-D score without selecting a new preset.
// node dev/practice/plain_pedal.mjs 8852
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {fileURLToPath} from 'node:url';
import {resolve} from 'node:path';
import {mkdir,readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';

const root=fileURLToPath(new URL('../../',import.meta.url));
const local=resolve(root,'local/instrument_practice');
const site=process.env.CONTINUONET_SITE || resolve(root,'../cbassuarez.github.io');
const pup=createRequire(resolve(site,'package.json'))('puppeteer-core');
const port=Number(process.argv[2]||8852);
assert.ok(Number.isInteger(port)&&port>=8850&&port<=8859);
const lab='http://127.0.0.1:'+port+'/labs/continuonet/';
const reference=JSON.parse(await readFile(resolve(local,'efc26d6fb775/pedal.json'),'utf8'));
const source=new URL(reference.presets.harpsichord.url);
const params=new URLSearchParams(source.hash.slice(1));
assert.equal(source.search,'?seed=71111');
assert.equal(params.get('s'),'71102');
assert.equal(params.get('i'),'harpsichord');
assert.ok(params.get('b').startsWith('D3*4 | '.repeat(5)+'C3*2 '));
const playingSeed=Number(process.argv[3]||71111);
assert.ok(Number.isSafeInteger(playingSeed)&&playingSeed>0);
const label=playingSeed===71111?'plain-pedal':'plain-pedal-'+playingSeed;
const url=lab+'?seed='+playingSeed+source.hash;
const info=await (await fetch(lab+'checkpoint.json')).json();
assert.ok(info.practice && /^[a-f0-9]{64}$/.test(info.session));
const out=resolve(local,info.session.slice(0,12));
await mkdir(out,{recursive:true});
const sha=data=>createHash('sha256').update(data).digest('hex');

async function render(page,{notes,length}) {
  const sr=44100;
  const {data,peak}=await page.evaluate(async({notes,length,sr})=>{
    const {Keyboard}=await import('./audio.js');
    const context=new OfflineAudioContext(2,Math.ceil((length+1.6)*sr),sr);
    const board=new Keyboard(context,'harpsichord');
    await board.load(new Set(notes.map(n=>n[0])),notes.some(n=>n[3]));
    for(const n of notes) board.note(...n);
    const audio=await context.startRendering();
    const pcm=new Int16Array(2*audio.length);
    let peak=0;
    for(let channel=0;channel<2;channel++) {
      const samples=audio.getChannelData(channel);
      for(let i=0;i<audio.length;i++) {
        peak=Math.max(peak,Math.abs(samples[i]));
        pcm[2*i+channel]=Math.round(samples[i]*32767);
      }
    }
    const bytes=new Uint8Array(pcm.buffer);
    let binary='';
    for(let i=0;i<bytes.length;i+=16384)
      binary+=String.fromCharCode(...bytes.subarray(i,i+16384));
    return {data:btoa(binary),peak};
  },{notes,length,sr});
  assert.ok(peak>.001 && peak<1,peak);
  const audio=Buffer.from(data,'base64'),header=Buffer.alloc(44);
  header.write('RIFF');header.writeUInt32LE(audio.length+36,4);header.write('WAVEfmt ',8);
  header.writeUInt32LE(16,16);header.writeUInt16LE(1,20);header.writeUInt16LE(2,22);
  header.writeUInt32LE(sr,24);header.writeUInt32LE(sr*4,28);header.writeUInt16LE(4,32);
  header.writeUInt16LE(16,34);header.write('data',36);header.writeUInt32LE(audio.length,40);
  const wav=Buffer.concat([header,audio]);
  await writeFile(resolve(out,label+'.wav'),wav);
  return {peak,sha256:sha(wav),sr};
}

const browser=await pup.launch({headless:true,pipe:true,executablePath:process.env.CHROME_PATH||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--mute-audio','--disable-background-networking','--disable-extensions']});
try {
  const errors=[],page=await browser.newPage();
  page.on('pageerror',error=>errors.push(String(error)));
  await page.setViewport({width:1440,height:900});
  await page.goto(url,{timeout:90000});
  await page.waitForSelector('html:not(.loading) #preset',{timeout:90000});
  assert.equal(await page.$eval('#instrument',el=>el.value),'harpsichord');
  await page.evaluate(async()=>{
    const {Performance,Keyboard}=await import('./audio.js');
    const add=Performance.prototype.add,note=Keyboard.prototype.note;
    window.strikes=[];
    Keyboard.prototype.note=function(m,a,b,k,...rest){
      if(window.player && this===player.instrument)
        strikes.push([m,a-player.start,b-player.start,k]);
      return note.call(this,m,a,b,k,...rest);
    };
    Performance.prototype.add=function(r,...args){
      window.player=this;
      const ret=add.call(this,r,...args);
      window.reading={seed:r.seed,sha:r.sha256,notes:structuredClone(this.notes),
        bass:this.bass.map(b=>b[0]),length:this.length,closed:this.closed,trace:r.trace};
      return ret;
    };
  });
  await page.click('#play');
  await page.waitForFunction(()=>window.reading && strikes.length &&
    player.now>=reading.bass[5]-.42 && document.querySelector('[data-sounding="4"]'),{timeout:180000});
  const screen=await page.screenshot({path:resolve(out,label+'.png')});
  const r=await page.evaluate(()=>({...reading,strikes:window.strikes,
    marks:[...document.querySelectorAll('#hand [data-key]')].map(el=>Number(el.dataset.key))}));
  await page.click('#stop');
  assert.equal(r.seed,playingSeed);
  assert.ok(r.closed && r.sha && r.bass.length===18 && r.bass[0]===0);
  assert.equal(new URLSearchParams(new URL(page.url()).hash.slice(1)).get('b'),params.get('b'));
  const take=await page.evaluate(async r=>{
    const {pack,unpack}=await import('./take.js');
    const {open}=await import('./address.js');
    const piece=open(new URLSearchParams(location.hash.slice(1)));
    return unpack(pack({...r,rounds:1}),piece);
  },r);
  const quantize=t=>Math.round(t*200)/200;
  assert.deepEqual(take.bass,r.bass.map(quantize));
  assert.deepEqual(take.notes,r.notes.toSorted((a,b)=>a[1]-b[1]||a[0]-b[0])
    .map(([m,on,off,k])=>[m,quantize(on),quantize(off),k]));
  const cut=r.bass[5];
  const played=r.notes.filter(n=>n[1]<cut);
  assert.ok(r.strikes.length>=played.length && r.marks.length);
  for(const [i,key] of played.entries())
    assert.ok(key.every((v,j)=>Math.abs(v-r.strikes[i][j])<1e-7),JSON.stringify([key,r.strikes[i]]));
  const bars=r.bass.slice(0,5).map((t,i)=>{
    const row=played.filter(n=>t<=n[1] && n[1]<r.bass[i+1]);
    assert.ok(row.some(n=>n[0]===50 && Math.abs(n[1]-t)<1e-7));
    return row.filter(n=>n[0]>50).map(n=>n[0]);
  });
  const extra=[...new Set(bars.flat().map(m=>m%12).filter(pc=>![2,5,9].includes(pc)))];
  const voice=await render(page,r);
  assert.deepEqual(errors,[]);
  const report={session:info.session,checkpoint:info.checkpoint,source:reference.session,url,
    ...r,savedNotes:take.notes.length,screenSHA256:sha(screen),voice,opening:{cut,bars,extra},errors};
  await writeFile(resolve(out,label+'.json'),JSON.stringify(report,null,2)+'\n');
  console.log(out,r.sha,report.opening,voice);
} finally {
  await browser.close();
}
