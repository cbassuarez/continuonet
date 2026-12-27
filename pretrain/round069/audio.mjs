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
const target='round069';
const dest=resolve(here,'..',target),local=resolve(root,'local',target);
const book=JSON.parse(await readFile(resolve(local,'links.json')));
const url='http://127.0.0.1:'+Number(process.argv[2]??8818)+'/labs/continuonet/';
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
  const take=(name,set=current)=>({...set.takes,...set.extra})['source-r069-'+name].take;
  const cases={...study.cases,...study.extra};
  const evidence=name=>cases['source-r069-'+name];
  for(const key of Object.keys(cases)){
    if(key==='source-r069-major')continue;
    const name=key.slice('source-r069-'.length);
    const a=take(name,old),b=take(name),caseInfo=evidence(name);
    const {at,instrument}=caseInfo,start=Math.max(0,at-1.35),end=Math.min(at+3.65,b.length+.68);
    assert.ok(at>.3);
    assert.ok(Math.abs(a.length-b.length)<.002501);
    assert.equal(a.bass.length,b.bass.length);
    assert.ok(a.bass.every((v,i)=>Math.abs(v-b.bass[i])<.002501));
    assert.deepEqual(a.notes.filter(n=>n[1]<at-1e-7),b.notes.filter(n=>n[1]<at-1e-7));
    const x=await play(a,start,end,instrument),y=await play(b,start,end,instrument);
    const prior=difference(x,y,.15,at-start-.065);
    const whole=difference(x,y);
    const landing=difference(x,y,at-start,at-start+1.25);
    assert.ok(prior.rms<1e-5);
    if(name==='control'){
      assert.deepEqual(a,b);
      assert.ok(whole.rms<1e-5);
      record.control=whole;
    }else{
      assert.ok(landing.rms>1e-5 && whole.first!==null);
      assert.ok(whole.first>=at-start-.005&&whole.first<at-start+1);
      const second=seconds(x.length/4)+.65;
      record.windows.push({name,instrument,start,end,at,second,prior,whole,landing});
      await save('continuonet-r069-'+name,[x,silence(.65),y]);
      console.log(name,instrument,second,whole.first,landing.relative);
    }
    const tail=Math.max(b.length,...b.notes.map(n=>n[2]))+.95;
    assert.ok(tail>caseInfo.seconds);
    await save('continuonet-r069-'+name+'-full',[await play(b,0,tail,instrument)]);
  }
  await writeFile(resolve(dest,'audio.json'),JSON.stringify(record,null,2)+'\n')
}finally{await browser.close()}
