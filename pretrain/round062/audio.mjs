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
const target='round062';
const dest=resolve(here,'..',target),local=resolve(root,'local',target);
const book=JSON.parse(await readFile(resolve(local,'links.json')));
const url='http://127.0.0.1:'+Number(process.argv[2]??8810)+'/labs/continuonet/';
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
  function difference(a,b,begin=0,end=a.length/(4*sr)){
    assert.equal(a.length,b.length);
    let n=0,first=null,energy=0,ref=0;
    for(let i=Math.round(begin*sr)*4;i<Math.min(a.length,Math.round(end*sr)*4);i+=2){
      const x=a.readInt16LE(i),y=b.readInt16LE(i);
      if(first===null&&x!==y)first=Math.floor(i/4)/sr;
      energy+=(x-y)**2;ref+=y**2;n++;
    }
    assert.ok(n>0&&ref>0);
    return {first,rms:Math.sqrt(energy/n)/32767,relative:Math.sqrt(energy/ref)};
  }
  const ungrouped=JSON.parse(await readFile(resolve(local,'isolated.json')));
  const take=(name,set=current)=>set.takes['source-r062-'+name].take;
  const evidence=name=>study.cases['source-r062-'+name];
  async function window(name,a,b,start,end,from,to){
    const x=await play(a,start,end),y=await play(b,start,end);
    const all=difference(x,y),target=difference(x,y,from-start,to-start);
    assert.ok(target.rms>1e-5 && all.first!==null);
    record.windows.push({name,start,end,second:seconds(x.length/4)+.65,from,to,all,target});
    await save('continuonet-'+name,[x,silence(.65),y]);
    return {x,y}
  }
  for(const [name,start,end] of [['together',2.96,5.61],['through',2.35,6.43],['neighbor',2.05,6.28],['major',3.69,5.06],['minor',3.69,5.06]]){
    const a=ungrouped[name],b=take(name);
    assert.equal(a.sha256,evidence(name).ablation.midi)
    const extras=evidence(name).extras;
    assert.ok(extras.every(n=>n.at>start&&n.off<end));
    const {x,y}=await window(name+'-group',a,b,start,end,extras[0].at,extras.at(-1).off);
    const contacts=[];
    for(const n of extras){
      // Isolate each partner with all other notes, releases, tempos and levels fixed.
      const notes=b.notes.filter(([m,t,u])=>m!==n.key || t!==n.at || u!==n.off);
      assert.equal(notes.length,b.notes.length-1);
      assert.ok(notes.some(([m,t])=>m===n.lead && t===n.at));
      const one=await play({...b,notes},start,end),at=n.at-start;
      const before=difference(one,y,at-.18,at-.005),alone=difference(one,y,at,at+.067);
      assert.ok(alone.rms>Math.max(.0001,before.rms*100));
      contacts.push({...n,acoustic:difference(x,y,at,at+.067),before,alone});
    }
    record.windows.at(-1).contacts=contacts;
    console.log(name,'first change',record.windows.at(-1).all.first,'relative',record.windows.at(-1).target.relative)
  }
  await window('turns',take('through',old),take('through'),0,6.53,.05,6.10);
  await window('thirds',take('major'),take('minor'),9.46,14.96,12.58,14.92);
  for(const name of ['together','through','flourish','neighbor','major','minor','binding','circle']){
    const t=take(name);
    await save('continuonet-'+name+'-full',[await play(t,0,t.length+.6)]);
  }
  await writeFile(resolve(dest,'audio.json'),JSON.stringify(record,null,2)+'\n')
}finally{await browser.close()}
