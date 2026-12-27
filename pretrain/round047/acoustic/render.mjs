// Stereo differences from the unmodified site instrument, with the entire prefix.
import {readFile,writeFile,mkdir} from 'node:fs/promises';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import {createRequire} from 'node:module';
import assert from 'node:assert/strict';
const here=fileURLToPath(new URL('.',import.meta.url));
const root=resolve(here,'../../..'),local=resolve(root,'local/round047/acoustic');
const site=process.env.CONTINUONET_SITE||resolve(root,'../cbassuarez.github.io');
const pup=createRequire(resolve(site,'package.json'))('puppeteer-core');
const sha=v=>createHash('sha256').update(v).digest('hex');
const info=JSON.parse(await readFile(resolve(here,'../../round046/routes.json'))).info;
const url='http://127.0.0.1:'+Number(process.argv[2]??8795)+'/labs/continuonet/';
const session=await (await fetch(url+'checkpoint.json')).json();
for(const k of ['checkpoint','model','ui','entry'])assert.equal(session[k],info[k]);
await mkdir(local,{recursive:true});
const sr=44100;
const entries=[],inputs={};
for(const group of ['pairs','planned']){
  const data=await readFile(resolve(local,'../contact/'+group+'.json'));
  inputs[group]=sha(data);
  const items=JSON.parse(data);
  for(const item of items){
    const prior=entries.find(r=>r.item.id===item.id);
    if(prior){
      assert.equal(group,'planned');
      if(JSON.stringify(prior.item.turn.take)===JSON.stringify(item.turn.take))continue;
    }
    const {plain,turn,event,plain_left,turn_left,next}=item;
    const [a,b]=[plain.take,turn.take];
    assert.equal(plain.config.instrument,'harpsichord');
    assert.deepEqual(a.bass,b.bass);
    assert.equal(a.length,b.length);
    assert.equal(plain_left.length,1);
    assert.equal(turn_left.length,3);
    const clip=(t,ids)=>t.notes.filter((_,i)=>!ids.includes(i)).sort((a,b)=>a[1]-b[1]||a[0]-b[0]);
    assert.deepEqual(clip(a,plain_left),clip(b,turn_left));
    const first=a.notes[plain_left[0]],tr=turn_left.map(i=>b.notes[i]);
    const following=a.notes[next[0]];
    assert.deepEqual(following,b.notes[next[1]]);
    assert.equal(first[0],tr[0][0]);
    assert.equal(first[0],tr[2][0]);
    assert.equal(first[1],tr[0][1]);
    assert.equal(first[2],tr[2][2]);
    assert.ok(tr[0][2]<=tr[1][1]&&tr[1][2]<=tr[2][1]);
    assert.ok([1,2].includes(first[0]-tr[1][0]));
    assert.equal(first[1],a.bass[event]);
    assert.equal(following[1],a.bass[event+1]);
    entries.push({item,group});
  }
}
assert.ok(entries.some(e=>e.group==='pairs'));
const report={checkpoint:info.checkpoint,inputs,script:sha(await readFile(fileURLToPath(import.meta.url))),
  plan:sha(await readFile(resolve(here,'PLAN.md'))),sr,rows:[],windows:[]};
const browser=await pup.launch({headless:true,executablePath:process.env.CHROME_PATH||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--mute-audio','--disable-background-networking']});
try{
  const page=await browser.newPage();
  const errors=[];
  page.on('pageerror',err=>errors.push(err.message));
  await page.goto(url+'instrument.json');
  async function run(item,save=false){
    return page.evaluate(async ({item,save,url,sr})=>{
      const {Keyboard}=await import(url+'audio.js');
      const {turn,plain,next,turn_left,event}=item;
      const a=plain.take,b=turn.take;
      const tr=turn_left.map(i=>b.notes[i]),bass=a.notes[next[0]];
      const at=tr[0][1],aux=tr[1][1],back=tr[2][1],arrival=bass[1];
      const then=a.bass[event+2],limit=Math.min(a.length,a.bass[event+3]??a.length);
      const end=Math.min(limit,Math.max(arrival+.55,(then??arrival)+.2));
      const frame=t=>Math.round(sr*t);
      async function mix(score,omit){
        const c=new OfflineAudioContext(2,frame(end),sr);
        const keys=new Keyboard(c,'harpsichord');
        const notes=score.notes.filter((n,i)=>i!==omit&&n[1]<end);
        await keys.load(new Set(notes.map(n=>n[0])),notes.some(n=>n[3]));
        for(const n of notes)keys.note(...n);
        const sound=await c.startRendering();
        return [sound.getChannelData(0),sound.getChannelData(1)];
      }
      const x=await mix(a),y=await mix(b);
      if(save){
        const begin=frame(Math.max(0,at-.16)),close=frame(Math.min(end,arrival+.55)),n=close-begin;
        function clip(signal){
          const pcm=new Int16Array(2*n);
          for(let j=0;j<n;j++)for(let ch=0;ch<2;ch++){
            const v=signal[ch][begin+j]*Math.min(1,j/(sr*.04),(n-j-1)/(sr*.1));
            if(Math.abs(v)>=1)throw Error('clipping');
            pcm[2*j+ch]=Math.round(v*32767);
          }
          let s='';
          const bytes=new Uint8Array(pcm.buffer);
          for(let j=0;j<bytes.length;j+=8192)s+=String.fromCharCode(...bytes.subarray(j,j+8192));
          return btoa(s);
        }
        return {n,aux:frame(aux)-begin,arrival:frame(arrival)-begin,a:clip(x),b:clip(y)};
      }
      const xx=await mix(a,next[0]),yy=await mix(b,next[1]),replay=await mix(b);
      function window(from,to){
        const start=frame(from),stop=frame(to);
        if(stop>frame(end)||start>=stop)throw Error('short window');
        let energy=0,change=0,repeated=0,incoming=0,interaction=0,peak=0;
        for(let ch=0;ch<2;ch++)for(let i=start;i<stop;i++){
          const l=x[ch][i],r=y[ch][i],n=l-xx[ch][i],m=r-yy[ch][i];
          energy+=(l*l+r*r)*.5;
          change+=(l-r)**2;
          incoming+=(n*n+m*m)*.5;
          interaction+=(n-m)**2;
          repeated+=(r-replay[ch][i])**2;
          peak=Math.max(peak,Math.abs(l-r));
        }
        const db=(a,b)=>b>0?10*Math.log10(Math.max(a/b,1e-16)):null;
        return {from,to,peak,vsMix:db(change,energy),repeat:db(repeated,energy),
          vsNext:db(change,incoming),nextInMix:db(incoming,energy),interaction:db(interaction,incoming)};
      }
      const nextEnd=then??a.length;
      if(nextEnd-arrival<.15)throw Error('insufficient next event');
      return {m:tr[0][0],aux:tr[1][0],following:bass[0],returnMs:1000*(tr[2][2]-back),
        gapMs:1000*(arrival-tr[2][2]),lead:window(0,at),first20:window(at,at+.02),neighbor:window(aux,back),
        home:window(back,back+.15),attack:window(arrival,arrival+.15),
        late:nextEnd-arrival>=.30?window(arrival+.15,arrival+.30):null,
        followingEvent:then&&end-then>=.15?window(then,then+.15):null};
    },{item,save,url,sr});
  }
  for(const {item,group} of entries){
    const {id,panel,index,event,role,shape}=item;
    const v=await run(item);
    if(v.lead.peak>=.00001||v.first20.peak>=.00001||v.neighbor.peak<=.001)console.log("Inspect",id,v.lead,v.first20,v.neighbor);
    assert.ok(Number.isFinite(v.attack.vsNext));
    if(v.attack.repeat>=-80)console.log("Repeat",id,v.attack);
    report.rows.push({id,group,panel,index,event,role,shape,...v});
    console.log(report.rows.length,entries.length,id,group,v.attack.vsNext.toFixed(2));
  }
  const sorted=report.rows.filter(r=>r.group==='pairs').sort((a,b)=>a.attack.vsNext-b.attack.vsNext);
  const chunks=[];
  const count=()=>chunks.reduce((x,b)=>x+b.length/4,0);
  for(const row of new Set([sorted[0],sorted.at(-1)])){
    const src=entries.find(e=>e.group==='pairs'&&e.item.id===row.id);
    const result=await run(src.item,true);
    if(chunks.length)chunks.push(Buffer.alloc(Math.round(.7*sr)*4));
    const plain=count();
    chunks.push(Buffer.from(result.a,'base64'),Buffer.alloc(Math.round(.32*sr)*4));
    const turn=count();
    chunks.push(Buffer.from(result.b,'base64'));
    assert.equal(count()-turn,result.n);
    report.windows.push({id:row.id,plain:plain/sr,turn:turn/sr,neighbor:(turn+result.aux)/sr,
      next:(turn+result.arrival)/sr,ratio:row.attack.vsNext});
  }
  const body=Buffer.concat(chunks),h=Buffer.alloc(44);
  h.write('RIFF'); h.writeUInt32LE(body.length+36,4); h.write('WAVEfmt ',8);
  h.writeUInt32LE(16,16);h.writeUInt16LE(1,20);h.writeUInt16LE(2,22);
  h.writeUInt32LE(sr,24);h.writeUInt32LE(sr*4,28);h.writeUInt16LE(4,32);
  h.writeUInt16LE(16,34);h.write('data',36);h.writeUInt32LE(body.length,40);
  const wave=Buffer.concat([h,body]);
  assert.deepEqual(errors,[]);
  report.audio={sha256:sha(wave),seconds:count()/sr};
  await writeFile(resolve(local,'continuonet-bass.wav'),wave);
  await writeFile(resolve(here,'signals.json'),JSON.stringify(report,null,1)+'\n');
}finally{await browser.close()}
