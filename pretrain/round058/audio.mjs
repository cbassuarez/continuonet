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
const target='round058';
const dest=resolve(here,'..',target),local=resolve(root,'local',target);
const book=JSON.parse(await readFile(resolve(local,'links.json')));
const url='http://127.0.0.1:'+Number(process.argv[2]??8806)+'/labs/continuonet/';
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
  const bank=async checkpoint=>JSON.parse(await readFile(resolve(local,'takes-player-'+checkpoint.slice(0,12),'source.json')));
  const old=await bank(JSON.parse(await readFile(resolve(dest,'before.json'))).checkpoint);
  const current=await bank(info.checkpoint);
  assert.deepEqual(current.takes['return-r058-ending'].take,current.takes['source-r058-ending'].take);
  assert.deepEqual(current.takes['source-r058-ending'].take,old.takes['source-r058-ending'].take);
  async function play(take,start,end){
    const result=await page.evaluate(async({url,take,sr,start,end})=>{
      const {Keyboard}=await import(url+'audio.js');
      const ctx=new OfflineAudioContext(2,Math.round(end*sr),sr);
      const keyboard=new Keyboard(ctx,'harpsichord');
      const notes=take.notes.filter(n=>n[1]<end);
      await keyboard.load(new Set(notes.map(n=>n[0])),notes.some(n=>n[3]));
      for(const [m,x,y,rank] of notes)keyboard.note(m,x,y,rank);
      const data=await ctx.startRendering(),begin=Math.round(start*sr),frames=data.length-begin;
      const pcm=new Int16Array(frames*2);
      let peak=0;
      for(let ch=0;ch<2;ch++){
        const wave=data.getChannelData(ch);
        for(let i=0;i<frames;i++){
          const v=wave[begin+i]*Math.min(1,i/(sr*.012),(frames-i-1)/(sr*.08));
          peak=Math.max(peak,Math.abs(v));
          pcm[2*i+ch]=Math.round(32767*v);
        }
      }
      let raw='';
      const b=new Uint8Array(pcm.buffer);
      for(let i=0;i<b.length;i+=8192)raw+=String.fromCharCode(...b.subarray(i,i+8192));
      return {pcm:btoa(raw),peak};
    },{url,take,sr,start,end});
    assert.ok(result.peak>.01 && result.peak<1);
    return Buffer.from(result.pcm,'base64');
  }
  for(const pair of study.memoryPairs){
    const {name,ids,at}=pair;
    if(name==='circle'||name==='wave'){
      const [a,b]=ids.map(id=>current.takes[id].take);
      assert.deepEqual(a.bass,b.bass);
      assert.ok(b.notes.length===a.notes.length+6);
      await save('continuonet-'+name,[await play(b,0,b.length+.5)]);
      await save('continuonet-'+name+'-ordinary',[await play(a,0,a.length+.5)]);
      const motion=study.cases[ids[1]].automatic;
      record.windows.push({name,at,bass:b.bass,attacks:motion.roll.attacks,
        last:b.bass.at(-1),end:motion.ending.mode,span:motion.roll.span/1000});
      continue;
    }
    const brush=name==='brush';
    const left=brush?current.takes[ids[0]]:old.takes[ids[1]],right=current.takes[ids[1]];
    assert.deepEqual(left.take.bass,right.take.bass);
    const start=at-.8,end=brush?right.take.bass[pair.event+3]-.02:right.take.length;
    const a=await play(left.take,start,end),b=await play(right.take,start,end);
    assert.equal(a.length,b.length);
    const rms=(s,t)=>{
      const low=Math.round(s*sr)*4,high=Math.round(t*sr)*4;
      let squares=0;
      for(let i=low;i<high;i+=2)squares+=((a.readInt16LE(i)-b.readInt16LE(i))/32767)**2;
      return Math.sqrt(2*squares/(high-low));
    };
    const lead=rms(.05,.78),delta=rms(.81,1.7);
    assert.ok(lead<.0001&&delta>.001);
    const mark={name,start,end,bass:[.8,seconds(a.length/4)+.6+.8],lead,delta,
                versions:brush?['ordinary','alternate']:['R056 declined','R058 declined']};
    record.windows.push(mark);
    console.log(mark);
    await save(brush?'continuonet-brush':'continuonet-spread',[a,silence(.6),b]);
  }
  await writeFile(resolve(dest,'audio.json'),JSON.stringify(record,null,1)+'\n');
}finally{await browser.close();}
