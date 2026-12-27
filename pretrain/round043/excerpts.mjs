// Short, level-matched windows from the real keyboard, with the full acoustic lead-in.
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
const target=process.argv[3]??'round043';
assert.ok(['round043','round044'].includes(target));
const dest=resolve(root,'pretrain',target),local=resolve(root,'local',target);
const ending=target==='round044';
const book=JSON.parse(await readFile(resolve(local,'links.json')));
const url='http://127.0.0.1:'+Number(process.argv[2]??8792)+'/labs/continuonet/';
const info=await (await fetch(url+'checkpoint.json')).json();
assert.equal(info.checkpoint,book.checkpoint);
const study=JSON.parse(await readFile(resolve(dest,'takes.json')));
const selections=study.memoryPairs.map(v=>v.name);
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
const playlist=[];
let pos=0;
try{
  const page=await browser.newPage();
  await page.goto(url+'instrument.json');
  for (const name of selections){
    const before='plain-'+name,after='return-'+name;
    const cfg=study.cases[after],change=study.changes[after];
    const clips=[];
    let start,stop;
    for (const id of [before,after]){
      const src=book.takes[id];
      assert.equal(src,study.fragments[id]);
      const excerpt=await page.evaluate(async ({url,src,sr,instrument,i,ending})=>{
        const [{open},{unpack},{Keyboard}]=await Promise.all(['address','take','audio'].map(n=>import(url+n+'.js')));
        const data=new URLSearchParams(src);
        const take=unpack(data.get('p'),open(data));
        const begin=Math.round((take.bass[i-(ending?2:1)]-.07)*sr),end=take.bass[i+1]??take.length;
        const length=Math.round((end+.74)*sr);
        const ctx=new OfflineAudioContext(2,length,sr),keys=new Keyboard(ctx,instrument);
        const notes=take.notes.filter(n=>n[1]<end);
        await keys.load(new Set(notes.map(n=>n[0])),notes.some(n=>n[3]));
        for(const [m,x,y,rank] of notes)keys.note(m,x,Math.min(end,y),rank);
        const sound=await ctx.startRendering(),frames=length-begin;
        const pcm=new Int16Array(2*frames);
        let peak=0;
        for(let ch=0;ch<2;ch++){
          const a=sound.getChannelData(ch);
          for(let j=0;j<frames;j++){
            const fade=Math.min(1,j/(sr*.04),(frames-j-1)/(sr*.12));
            const value=fade*a[begin+j];
            peak=Math.max(peak,Math.abs(value));
            pcm[2*j+ch]=Math.round(value*32767);
          }
        }
        let string='';
        const bytes=new Uint8Array(pcm.buffer);
        for(let j=0;j<bytes.length;j+=8192)string+=String.fromCharCode(...bytes.subarray(j,j+8192));
        return {begin,end,peak,pcm:btoa(string)};
      },{url,src,sr,instrument:cfg.instrument,i:change.position,ending});
      assert.ok(excerpt.peak>.02 && excerpt.peak<1);
      if(start!==undefined){assert.equal(start,excerpt.begin);assert.equal(stop,excerpt.end)}
      start=excerpt.begin;stop=excerpt.end;
      clips.push(Buffer.from(excerpt.pcm,'base64'));
    }
    const [a,b]=clips;
    assert.equal(a.length,b.length);
    const departure=Math.round(sr*change.join)-start;
    // Keyboard.pipe starts its crossfade up to 45 + 75 ms before key-up.
    // Allow for codec quantization and compressor lookahead on either instrument.
    const lead=cfg.instrument==='organ' ? .135 : .015;
    let pre=0,during=0;
    for(let i=0;i<a.length;i+=2){
      const d=Math.abs(a.readInt16LE(i)-b.readInt16LE(i))/32767;
      if(i/4<departure-sr*lead)pre=Math.max(pre,d);
      if(i/4>=departure && (start+i/4)<stop*sr)during=Math.max(during,d);
    }
    assert.ok(during>.001,JSON.stringify({name,pre,during}));
    const pair=[a,silence(.32),b];
    const start2=(a.length+pair[1].length)/4;
    const item={name,plain:seconds(pos),planned:seconds(pos+start2),
      arrival:seconds(pos+start2+departure),lead,pre,during};
    record.windows.push(item);
    await save(name,pair);
    playlist.push(...pair,silence(.7));
    pos=playlist.reduce((n,p)=>n+p.length/4,0);
    console.log(item);
  }
  await save(ending?'continuonet-endings':'continuonet-sevenths',playlist.slice(0,-1));
  await writeFile(resolve(dest,'excerpts.json'),JSON.stringify(record,null,2)+'\n');
}finally{await browser.close()}
