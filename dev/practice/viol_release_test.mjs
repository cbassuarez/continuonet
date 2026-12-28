// Frozen R106 catalog timing, two mounted voices. No fresh model draws.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {createRequire} from 'node:module';
import {fileURLToPath} from 'node:url';
import {resolve} from 'node:path';
import {mkdir,readFile,writeFile} from 'node:fs/promises';

const root=fileURLToPath(new URL('../../',import.meta.url));
const site=process.env.CONTINUONET_SITE || resolve(root,'../cbassuarez.github.io');
const local=resolve(root,'local/instrument_practice');
const pup=createRequire(resolve(site,'package.json'))('puppeteer-core');
const lab='http://127.0.0.1:'+Number(process.argv[2]||8852)+'/labs/continuonet/';
const sha=bytes=>createHash('sha256').update(bytes).digest('hex');
const info=await (await fetch(lab+'checkpoint.json')).json();
assert.ok(info.practice && info.recordings.viol && info.upbeat);
const out=resolve(local,info.session.slice(0,12));
await mkdir(out,{recursive:true});
const input=await readFile(resolve(local,'course-fidelity-71102.json'));
const credit=JSON.parse(await readFile(resolve(root,'pretrain/instrument_practice/course_fidelity.json')));
assert.equal(sha(input),credit.schedule);
const schedule=JSON.parse(input);
const phrase=schedule.filter(([name,m,t])=>name==='Siciliana'&&t>=80&&t<86.6)
  .map(([,m,t,u,tag])=>[m,t,u,tag]);
const event=phrase.find(([m,t])=>m===52&&Math.abs(t-83.0703675)<1e-6);
assert.ok(event && event[3]===135 && phrase.length===8);
const modules={};
for(const name of ['strings.js','control-strings.js']){
  const r=await fetch(lab+name); assert.equal(r.status,200);
  modules[name]=sha(Buffer.from(await r.arrayBuffer()));
}
assert.notEqual(modules['strings.js'],modules['control-strings.js']);
const browser=await pup.launch({headless:true,pipe:true,executablePath:process.env.CHROME_PATH||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--mute-audio','--disable-background-networking','--disable-extensions']});
try {
  const page=await browser.newPage();
  const errors=[];
  page.on('pageerror',e=>errors.push(String(e)));
  await page.goto(lab+'checkpoint.json');
  const report=await page.evaluate(async ({phrase,event})=>{
    const {Strings:before}=await import('./control-strings.js');
    const {Strings:after}=await import('./strings.js');
    const {Keyboard}=await import('./audio.js');
    const fs=44100;
    const decoded=new after(new OfflineAudioContext(1,fs,fs),'viol');
    await decoded.load(Array.from({length:32},(_,i)=>i+38));
    const board=(Voice,c)=>Object.assign(new Voice(c,'viol'),{ready:decoded.ready,notes:decoded.notes});
    const layers=['p','mf','f'];
    const choices=[];
    for(let key=38;key<70;key++){
      [62,57,52,48,43,38].forEach((n,j)=>{
        if(key<n||key>n+7)return;
        for(const layer of [0,1,2])for(const color of [0,256]){
          if(color && !decoded.notes[key].some(r=>r.technique==='tasto'&&
              r.course===j+1&&r.layer===layers[layer]))continue;
          choices.push([key,.245,2*(j+1)+16*layer+color+128*(n===key)]);
        }
      });
    }
    const requested=[...choices,[event[0],event[2]-event[1],event[3]],[43,.504600405,154],
      [38,9,156],[52,9,135],[52,.16,135|64],[55,.11,6+16+64]];
    async function clips(Voice,rows){
      const length=rows.reduce((t,[,d])=>t+d+1.5,0);
      const c=new OfflineAudioContext(1,Math.ceil((length+.1)*fs),fs);
      const b=board(Voice,c),data=[];
      let i=0;
      for(const [key,d,tag] of rows){
        const bus=c.createGain();
        bus.connect(c.destination);
        const file=b.note(key,i/fs,i/fs+d,bus,tag);
        data.push({key,d,tag,file,i});
        i+=Math.ceil((d+1.5)*fs);
      }
      const y=(await c.startRendering()).getChannelData(0);
      return data.map(v=>({file:v.file,x:y.slice(v.i,v.i+Math.round((v.d+1.3)*fs))}));
    }
    function rms(x,l,r){
      let q=0;for(let i=l;i<r;i++)q+=x[i]**2;
      return Math.sqrt(q/(r-l));
    }
    const tests=[];
    for(let at=0;at<requested.length;at+=24){
      const rows=requested.slice(at,at+24);
      const orig=await clips(before,rows),trial=await clips(after,rows);
      for(let j=0;j<rows.length;j++){
        const [m,d,tag]=rows[j],a=orig[j].x,b=trial[j].x;
        if(orig[j].file!==trial[j].file)throw Error('Changed source');
        let first=-1,peak=0;
        for(let k=0;k<a.length;k++){
          peak=Math.max(peak,Math.abs(b[k]));
          if(first===-1&&Math.abs(a[k]-b[k])>1.e-6)first=k/fs;
        }
        const width=Math.min(.055,d*.38),lo=Math.round((d-width)*fs),hi=Math.round(d*fs);
        const rise=x=>20*Math.log10(rms(x,Math.round((lo+hi)/2),hi)/rms(x,2*lo-hi,lo));
        if(first!==-1&&first<d-width-2/fs)throw Error('Changed attack');
        tests.push({m,d,tag,file:orig[j].file,first,control:rise(a),corrected:rise(b),peak});
      }
    }
    // The same instrument, acoustic space, pressure and score. Only the
    // original sample release method changes between the two readings.
    const start=phrase[0][1];
    async function render(Voice){
      const len=Math.ceil((phrase.at(-1)[2]-start+1.7)*fs);
      const c=new OfflineAudioContext(2,len,fs);
      const v=new Keyboard(c,'viol');
      v.strings=board(Voice,c);
      const files=phrase.map(([m,a,b,tag])=>v.note(m,a-start,b-start,tag));
      const y=await c.startRendering();
      const pcm=new Int16Array(2*len);
      let peak=0;
      for(let ch=0;ch<2;ch++){
        const x=y.getChannelData(ch);
        for(let i=0;i<len;i++){
          peak=Math.max(peak,Math.abs(x[i]));
          pcm[i*2+ch]=Math.round(32767*x[i]);
        }
      }
      return {pcm,peak,files};
    }
    const a=await render(before),b=await render(after);
    const shift=(a.pcm.length/2)/fs+.65;
    const joined=new Int16Array(a.pcm.length+b.pcm.length+2*Math.round(.65*fs));
    joined.set(a.pcm); joined.set(b.pcm,joined.length-b.pcm.length);
    const edge=event[2]-start-.055;
    let signal=0,delta=0,first;
    for(let i=0;i<a.pcm.length;i++){
      const time=Math.floor(i/2)/fs,diff=b.pcm[i]-a.pcm[i];
      if(first==null&&Math.abs(diff)>1)first=time;
      if(time>=edge&&time<edge+.3){signal+=a.pcm[i]**2;delta+=diff**2;}
    }
    const raw=new Uint8Array(joined.buffer);
    let text='';
    for(let i=0;i<raw.length;i+=16384)text+=String.fromCharCode(...raw.subarray(i,i+16384));
    return {mapped:choices.length,tests,peak:Math.max(a.peak,b.peak),files:a.files,
      sameFiles:JSON.stringify(a.files)===JSON.stringify(b.files),shift,edge,first,
      relativeDb:10*Math.log10(delta/signal),bytes:btoa(text)};
  },{phrase,event});
  const {mapped,tests,bytes,...stats}=report;
  const all=tests.slice(0,mapped);
  const over=k=>all.filter(t=>t[k]>4).length;
  const [e3,g2,d2Held,e3Held,...slurred]=tests.slice(mapped);
  const summary={session:info.session,checkpoint:info.checkpoint,schedule:sha(input),modules,
    mapped,changed:all.filter(t=>t.first>=0).length,over4dB:[over('control'),over('corrected')],
    e3,g2,d2Held,e3Held,slurred,phrase,...stats};
  console.log(summary);
  assert.deepEqual(errors,[]);
  assert.equal(mapped,162);
  assert.ok(tests.every(t=>Number.isFinite(t.control)&&Number.isFinite(t.corrected)&&t.peak>0&&t.peak<1));
  assert.ok(over('corrected')<over('control'));
  assert.ok(e3.control>6&&e3.corrected<3&&g2.control>6&&g2.corrected<3.5);
  assert.ok([d2Held,e3Held,...slurred].every(t=>t.first===-1));
  assert.ok(stats.sameFiles&&stats.peak>0&&stats.peak<1&&stats.relativeDb>-45);
  assert.ok(stats.first>=stats.edge && stats.first<stats.edge+.015);
  const chunk=Buffer.from(bytes,'base64'), header=Buffer.alloc(44);
  header.write('RIFF');header.writeUInt32LE(36+chunk.length,4);header.write('WAVEfmt ',8);
  header.writeUInt32LE(16,16);header.writeUInt16LE(1,20);header.writeUInt16LE(2,22);
  header.writeUInt32LE(44100,24);header.writeUInt32LE(44100*4,28);
  header.writeUInt16LE(4,32);header.writeUInt16LE(16,34);header.write('data',36);
  header.writeUInt32LE(chunk.length,40);
  const wav=Buffer.concat([header,chunk]);
  summary.wav='Siciliana-release-pair.wav';
  summary.sha256=sha(wav);
  await writeFile(resolve(out,summary.wav),wav);
  await writeFile(resolve(out,'viol-release.json'),JSON.stringify({...summary,tests:all},null,2)+'\n');
} finally {
  await browser.close();
}
