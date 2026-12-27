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
const target='round060';
const dest=resolve(here,'..',target),local=resolve(root,'local',target);
const book=JSON.parse(await readFile(resolve(local,'links.json')));
const url='http://127.0.0.1:'+Number(process.argv[2]??8808)+'/labs/continuonet/';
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
  assert.deepEqual(current.takes['return-r060-ending'].take,current.takes['source-r060-ending'].take);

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
  // Replay the old and new played schedules through exactly the same instrument.
  const compare=async(name,id,start,duration)=>{
    const jobs=[old,current].map(x=>x.takes['source-r060-'+id]);
    assert.deepEqual(jobs[0].config,jobs[1].config);
    const clips=[], windows=[];
    for(const {take} of jobs){
      const t=start(take),u=t+duration;
      clips.push(await play(take,t,u));
      windows.push([t,u]);
    }
    const [a,b]=clips;
    assert.ok(Math.abs(a.length-b.length)<=4);
    let sum=0,max=0;
    for(let j=0;j<Math.min(a.length,b.length);j+=2){
      const d=(a.readInt16LE(j)-b.readInt16LE(j))/32767;
      sum+=d*d;
      max=Math.max(max,Math.abs(d));
    }
    const difference=Math.sqrt(sum*2/a.length);
    assert.ok(difference>.001);
    record.windows.push({name,id,windows,second:seconds(a.length/4)+.6,difference,max});
    await save('continuonet-'+name,[a,silence(.6),b]);
  };
  await compare('wave-comparison','wave',()=>0,7.9);
  const arms=JSON.parse(await readFile(resolve(local,'controls.json')));
  const wave=current.takes['source-r060-wave'].take;
  assert.deepEqual(arms.wave.whole.notes,wave.notes);
  for (const [key,title] of [['clockOnly','range'],['noHistory','memory']]) {
    const a=await play(arms.wave[key],0,7.3),b=await play(wave,0,7.3);
    assert.notDeepEqual(a,b);
    await save('continuonet-'+title,[a,silence(.6),b]);
  }
  const studyBoth=[old,current].map(x=>x.takes['return-r060-wave']);
  assert.deepEqual(studyBoth[0].config,studyBoth[1].config);
  await save('continuonet-wave-brush-comparison',[await play(studyBoth[0].take,0,10),
       silence(.6),await play(studyBoth[1].take,0,10)]);
  for(const name of ['wave','circle']){
    const a=current.takes['source-r060-'+name].take;
    const b=current.takes['return-r060-'+name].take;
    assert.deepEqual(a.bass,b.bass);
    assert.equal(b.notes.length,a.notes.length+6);
    await save('continuonet-'+name,[await play(a,0,a.length+.6)]);
    await save('continuonet-'+name+'-brush',[await play(b,0,b.length+.6)]);
    const active=study.cases['return-r060-'+name].automatic;
    record.windows.push({name,bass:a.bass,end:active.ending.mode,attacks:active.roll.attacks});
  }
  await writeFile(resolve(dest,'audio.json'),JSON.stringify(record,null,2)+'\n');
  console.log(record.windows);
}finally{await browser.close();}
