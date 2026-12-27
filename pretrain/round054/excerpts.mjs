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
const target=process.argv[3]??'round054';
assert.ok(['round054','round055'].includes(target));
const dest=resolve(here,'..',target),local=resolve(root,'local',target);
const book=JSON.parse(await readFile(resolve(local,'links.json')));
const url='http://127.0.0.1:'+Number(process.argv[2]??8803)+'/labs/continuonet/';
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
const groups=[
  ['endings',['plain','spread','neighbor','flourish','combined']],
  ['elisions',['plain','link-repeat','link-neighbor','wave','running-repeat','running-neighbor']],
  ['rolling',['running-neighbor','arc','circle','fan']],
  ['through',['auto-54349']]
];
if(target==='round055')groups.push(
  ['figures',['plain','repeat','neighbor']],
  ['inner',['plain','repeat','neighbor']],
  ['thirds',['major','minor']]
);
const trimMs=x=>Math.round(x*1000)/1000;
try{
  const page=await browser.newPage();
  await page.goto(url+'instrument.json');
  for (const [kind,names] of groups){
    const parts=[],clips=new Map();
    let pos=0;
    for(const name of names){
      const id=(name==='plain'?'source':'return')+(['figures','inner','thirds'].includes(kind)?'-r055-':'-r054-')+name;
      const src=book.takes[id],cfg=study.cases[id];
      assert.equal(src,study.fragments[id]);
      const excerpt=await page.evaluate(async ({url,src,sr,instrument,kind,name})=>{
        const [{open},{unpack},{Keyboard}]=await Promise.all(['address','take','audio'].map(n=>import(url+n+'.js')));
        const data=new URLSearchParams(src);
        const take=unpack(data.get('p'),open(data));
        const bar=kind==='endings'?take.bass.at(-1):kind==='thirds'?take.bass[6]:take.bass[1];
        const from=kind==='thirds'?take.bass[5]-.33:kind==='endings'?bar-.82:kind==='elisions'?bar-1.55:0;
        const begin=Math.round(from*sr);
        const end=['figures','inner'].includes(kind)?bar+1.46:kind==='elisions'?bar+1.21:kind==='rolling'?take.bass[name==='running-neighbor'?4:2]+.55:take.length+.76;
        const length=Math.round(end*sr);
        const ctx=new OfflineAudioContext(2,length,sr),keys=new Keyboard(ctx,instrument);
        // This inner-voice reduction is specific to the opening 53 and 6 of seed 55104.
        // Check the included keys against the actual score before filtering.
        const notes=take.notes.filter(n=>n[1]<end && (kind!=='inner'||[48,45,72,74].includes(n[0])));
        if(kind==='inner'){
          const selected=notes.map(n=>n[0]).join(',');
          const expected={plain:'48,72,45,72',repeat:'48,72,72,45,72',neighbor:'48,72,74,45,72'};
          if(selected!==expected[name])throw Error('Unexpected inner voice '+selected);
        }
        await keys.load(new Set(notes.map(n=>n[0])),notes.some(n=>n[3]));
        for(const [m,x,y,rank] of notes)keys.note(m,x,y,rank);
        const sound=await ctx.startRendering(),frames=length-begin;
        const pcm=new Int16Array(2*frames);
        let peak=0;
        for(let ch=0;ch<2;ch++){
          const a=sound.getChannelData(ch);
          for(let j=0;j<frames;j++){
            const fade=Math.min(1,begin?j/(sr*.04):1,(frames-j-1)/(sr*.12));
            const value=fade*a[begin+j];
            peak=Math.max(peak,Math.abs(value));
            pcm[2*j+ch]=Math.round(value*32767);
          }
        }
        let string='';
        const bytes=new Uint8Array(pcm.buffer);
        for(let j=0;j<bytes.length;j+=8192)string+=String.fromCharCode(...bytes.subarray(j,j+8192));
        return {begin,end,bar,peak,pcm:btoa(string)};
      },{url,src,sr,instrument:cfg.instrument,kind,name});
      assert.ok(excerpt.peak>.02 && excerpt.peak<1);
      const clip=Buffer.from(excerpt.pcm,'base64');
      clips.set(name,clip);
      const at=excerpt.bar-excerpt.begin/sr;
      const item={kind,name,offset:seconds(pos),bar:trimMs(pos/sr+at),
        duration:seconds(clip.length/4),peak:excerpt.peak};
      if(['endings','elisions','figures','inner'].includes(kind)){
        const reference=name.startsWith('running')?'wave':'plain';
        if(reference!==name&&name!=='wave'){
          const control=clips.get(reference);
          assert.equal(control.length,clip.length);
          // The running turn changes the release of the preceding C 342 ms before the bar.
          const lead=kind==='endings'?.02:.40;
          let pre=0,before=0,after=0,energy=0;
          for(let i=0;i<clip.length;i+=2){
            const t=i/4/sr-at;
            const d=Math.abs(clip.readInt16LE(i)-control.readInt16LE(i))/32767;
            if(t < -lead)pre=Math.max(pre,d);
            if(-lead<=t && t<-.01)before=Math.max(before,d);
            if(t>=0 && t<2.7)after=Math.max(after,d);
            if(t>=-lead)energy+=d*d;
          }
          Object.assign(item,{reference,pre,before,after,differenceRms:Math.sqrt(energy/(clip.length/2))});
          assert.ok(pre<.001 && after>.01 && (kind==='endings'||before>.01),JSON.stringify(item));
        }
      }
      record.windows.push(item);
      console.log(item);
      const tail=silence(.38);
      parts.push(clip,tail);
      pos+=(clip.length+tail.length)/4;
    }
    await save('continuonet-'+kind,parts.slice(0,-1));
  }
  await writeFile(resolve(dest,'excerpts.json'),JSON.stringify(record,null,2)+'\n');
}finally{await browser.close()}
