// Identical sampler gains, short windows from the real keyboard, with the full acoustic lead-in.
import {createRequire} from 'node:module';
import {resolve} from 'node:path';
import {context} from './context.mjs';
import assert from 'node:assert/strict';
import {readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
const {root,dir:dest,local,version}=context(process.argv[3]);
const site=process.env.CONTINUONET_SITE || resolve(root,'../cbassuarez.github.io');
const pup=createRequire(resolve(site,'package.json'))('puppeteer-core');
const book=JSON.parse(await readFile(resolve(local,'links.json')));
const url='http://127.0.0.1:'+Number(process.argv[2]??8824)+'/labs/continuonet/';
const info=await (await fetch(url+'checkpoint.json')).json();
assert.equal(info.checkpoint,book.checkpoint);
const study=JSON.parse(await readFile(resolve(dest,'takes.json')));
const browser=await pup.launch({headless:true,executablePath:process.env.CHROME_PATH||
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    args:['--mute-audio','--disable-background-networking']});
const sr=44100;
const record={session:info.session,checkpoint:info.checkpoint,sr,windows:[],files:{}};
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
  const before=JSON.parse(await readFile(resolve(dest,'before.json')));
  const takes={};
  for(const [id,r]of Object.entries(study.cases)){
    const {label:name,instrument,at}=r;
    const b=current.takes[id].take;
    if(name==='slide'){
      assert.ok(!(id in old.takes));
      const solo=await play(b,0,b.length+.98,instrument);
      await save('continuonet-r'+version+'-slide',[solo]);
      continue;
    }
    const a=old.takes[id].take;
    assert.deepEqual(old.takes[id].config,current.takes[id].config);
    const previous=before.cases[id];
    assert.deepEqual(previous.keys,r.keys);
    const end=Math.max(a.length,b.length,...a.notes.map(n=>n[2]),...b.notes.map(n=>n[2]))+.98;
    const x=await play(a,0,end,instrument),y=await play(b,0,end,instrument);
    const control=name==='spaced',first=previous.slots[0].first/1000;
    const early=difference(x,y,0,first+.021);
    const whole=difference(x,y);
    const start=Math.max(first-.34,0);
    const stop=Math.min(end,Math.max(r.slots[0].back,previous.slots[0].back)/1000+.23);
    const exposed=difference(x,y,start,stop);
    const second=seconds(x.length/4)+.65;
    assert.ok(early.rms<1e-5,name);
    if(control){assert.equal(previous.sha256,r.sha256);assert.ok(whole.rms<1e-5)}
    else{
      assert.ok(exposed.rms>1e-4&&exposed.first!==null);
      assert.ok(r.slots[0].clear>previous.slots[0].clear);
      await save('continuonet-r'+version+'-'+name,[x,silence(.65),y]);
      if(name==='hold-major'){
        // Cut before the later D turn, without changing any timing or gains.
        const onset=t=>t.notes.filter(n=>n[1]<1.65).map(([m,on,off,h])=>[m,on,h]);
        assert.deepEqual(onset(a),onset(b));
        const crop=async t=>await play(t,0,2.65,instrument);
        await save('continuonet-r'+version+'-opening',[await crop(a),silence(.55),await crop(b)]);
      }
    }
    takes[name]=y;
    record.windows.push({name,instrument,control,start,stop,end,at,second,whole,exposed,early});
    console.log(name,whole.first,exposed.relative);
  }
  await save('continuonet-r'+version+'-thirds',[takes['hold-major'],silence(.65),takes['hold-minor']]);
  await writeFile(resolve(dest,'sound.json'),JSON.stringify(record,null,2)+'\n');
}finally{await browser.close()}
