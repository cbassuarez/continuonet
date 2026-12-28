// Identical sampler gains, short windows from the real keyboard, with the full acoustic lead-in.
import {createRequire} from 'node:module';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
import {readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
const dest=fileURLToPath(new URL('.',import.meta.url));
const root=resolve(dest,'../..'),local=resolve(root,'local/round167');
const site=process.env.CONTINUONET_SITE || resolve(root,'../cbassuarez.github.io');
const pup=createRequire(resolve(site,'package.json'))('puppeteer-core');
const input=JSON.parse(await readFile(resolve(local,'memory.json')));
const url='http://127.0.0.1:'+Number(process.argv[2]??8845)+'/labs/continuonet/';
const info=await (await fetch(url+'checkpoint.json')).json();
const study=JSON.parse(await readFile(resolve(dest,'memory.json')));
const hashes=JSON.parse(await readFile(resolve(dest,'../round024/samples/results.json'))).sha256;
for(const path of ['instrument.json','audio.js','samples/room.flac']){
  const raw=await (await fetch(url+path)).arrayBuffer();
  assert.equal(createHash('sha256').update(Buffer.from(raw)).digest('hex'),hashes[path.split('/').at(-1)]);
}
const browser=await pup.launch({headless:true,executablePath:process.env.CHROME_PATH||
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    args:['--mute-audio','--disable-background-networking']});
const sr=44100;
const record={sampler:info.session,checkpoint:study.checkpoint,sr,windows:[],files:{}};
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
  async function play(take,start,end,instrument){
    const result=await page.evaluate(async({url,take,sr,start,end,instrument})=>{
      const {Keyboard}=await import(url+'audio.js');
      const ctx=new OfflineAudioContext(2,Math.round(end*sr),sr);
      const keyboard=new Keyboard(ctx,instrument);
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
    },{url,take,sr,start,end,instrument});
    assert.ok(result.peak>.01 && result.peak<1);
    return Buffer.from(result.pcm,'base64');
  }
  function difference(a,b,begin=0,end=a.length/(4*sr)){
    assert.equal(a.length,b.length);
    let n=0,first=null,energy=0,ref=0;
    for(let i=Math.round(begin*sr)*4;i<Math.min(a.length,Math.round(end*sr)*4);i+=2){
      const x=a.readInt16LE(i),y=b.readInt16LE(i);
      if(first===null&&Math.abs(x-y)>8)first=Math.floor(i/4)/sr;
      energy+=(x-y)**2;ref+=y**2;n++;
    }
    assert.ok(n>0&&ref>0);
    return {first,rms:Math.sqrt(energy/n)/32767,relative:Math.sqrt(energy/ref)};
  }
  for(const [steps,p] of Object.entries(input)){
    const trace=study.examples[p.label], instrument=p.source[1].instrument;
    const x=p.target;
    assert.equal(trace.steps,Number(steps));
    assert.equal(study.selected[steps],p.label);
    const finish=x+1.46;
    const [a,b]=[await play(p.earlier,0,finish,instrument),await play(p.current,0,finish,instrument)];
    const before=difference(a,b,0,x-.28);
    const gesture=difference(a,b,x-.25,x+.55);
    assert.ok(before.rms<1e-5&&gesture.rms>.001);
    assert.ok(gesture.first>=x-.252 && gesture.first<=x+.02);
    for(const [arm,pitch] of [['earlier',trace.pitches[0]],['current',trace.pitches[1]]]){
      assert.ok(p[arm].notes.some(([m,t])=>m===pitch&&Math.abs(t-x)<1e-8));
    }
    await save('memory-'+steps,[a,silence(.88),b]);
    const result={steps:Number(steps),label:p.label,hiddenFirst:x,restoredAt:seconds(a.length/4)+.88,
                  restoredKey:x+a.length/(4*sr)+.88,before,gesture};
    assert.ok(result.restoredKey<record.files["memory-"+steps].duration && result.restoredAt>finish);
    console.log(result);
    record.windows.push(result);
  }
  await writeFile(resolve(dest,'sound.json'),JSON.stringify(record,null,2)+'\n');
}finally{await browser.close()}
