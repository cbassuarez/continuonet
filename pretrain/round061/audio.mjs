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
const target='round061';
const dest=resolve(here,'..',target),local=resolve(root,'local',target);
const book=JSON.parse(await readFile(resolve(local,'links.json')));
const url='http://127.0.0.1:'+Number(process.argv[2]??8809)+'/labs/continuonet/';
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
  const take=(name,kind='source',set=current)=>set.takes[kind+'-r061-'+name].take;
  const changed=(a,b)=>a.notes.filter(n=>!b.notes.some(r=>r.every((x,i)=>x===n[i])));
  async function compare(name,a,b,start,end,from,to){
    const x=await play(a,start,end),y=await play(b,start,end);
    const all=difference(x,y),target=difference(x,y,from-start,to-start);
    console.log(name,all.first,target.relative);
    assert.ok(target.rms>1e-5 && all.first!==null);
    record.windows.push({name,start,end,second:seconds(x.length/4)+.65,from,to,all,target});
    await save('continuonet-'+name,[x,silence(.65),y]);
  }
  for(const [name,i,n,v] of [['brush',2,2,2],['held',4,2,3],['short',0,3,2]]){
    const a=take(name),b=take(name,'return'),t=a.bass[i],u=a.bass[i+1];
    assert.deepEqual(a.bass,b.bass);
    assert.equal(a.length,b.length);
    const prior=changed(a,b),added=changed(b,a);
    assert.equal(prior.length,n);
    assert.equal(added.length,n*v);
    assert.ok([...prior,...added].every(e=>e[1]>=t&&e[2]<=u+.000001));
    for(const [m,,end] of prior){
      const keys=added.filter(r=>r[0]===m);
      assert.equal(keys.length,v);assert.equal(keys.at(-1)[2],end);
      for(let k=1;k<v;k++)assert.ok(keys[k][1]-keys[k-1][2]>=.070);
    }
    const start=Math.max(0,t-.68);
    await compare(name,a,b,start,Math.max(start+2.4,u+.7),t,added.at(-1)[1]+.25);
  }
  const bass=take('bass'),previous=take('bass','source',old);
  const [long]=changed(bass,previous),[short]=changed(previous,bass);
  assert.equal(changed(bass,previous).length,1);assert.equal(changed(previous,bass).length,1);
  assert.equal(long[0],51);assert.equal(short[0],51);assert.equal(long[1],short[1]);
  assert.ok(long[2]-short[2]>1.38);
  await compare('bass',previous,bass,bass.bass[5]-.7,bass.bass[6]+1.58,short[2],long[2]);
  const major=take('major'),minor=take('minor');
  for(const [reading,m] of [[major,71],[minor,70]]){
    const pitches=t=>reading.notes.filter(r=>r[1]<=t&&r[2]>t).map(r=>r[0]).sort((x,y)=>x-y);
    assert.deepEqual(pitches(reading.bass[2]+.15),[44,67,72,77]);
    assert.deepEqual(pitches(reading.bass[3]+.15),[43,67,m,74]);
    assert.ok(reading.notes.some(r=>r[0]===67&&r[1]<=reading.bass[2]+.15&&r[2]>reading.bass[3]+.15));
  }
  await compare('thirds',major,minor,major.bass[2]-.45,major.bass[3]+1.39,major.bass[3],major.bass[3]+.8);
  for(const name of ['held','short','wave']){
    const t=take(name,'return');
    await save('continuonet-'+name+'-full',[await play(t,0,t.length+.75)]);
  }
  await writeFile(resolve(dest,'audio.json'),JSON.stringify(record,null,1)+'\n');
}finally{await browser.close()}
