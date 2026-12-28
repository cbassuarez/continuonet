// node dev/practice/low_fifth_keys.mjs
// One isolated recorded key in each fresh OfflineAudioContext. Five sends
// enter the compressor in the practice room. Monitor their unscaled sum
// at its input. No coupler, limiting, normalization or exported audio.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {createRequire} from 'node:module';
import {readFile,writeFile,mkdir} from 'node:fs/promises';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';

const root=fileURLToPath(new URL('../../',import.meta.url));
const site=process.env.CONTINUONET_SITE||resolve(root,'../cbassuarez.github.io');
const puppeteer=createRequire(resolve(site,'package.json'))('puppeteer-core');
const local=resolve(root,'local/instrument_practice/low_fifth');
const base='http://127.0.0.1:65445/labs/continuonet/';
const pin='cb08837e124bfde714e2703d7422f4b8a7ac2d70b97af2791d88fa4a52b68624';
const hash=bytes=>createHash('sha256').update(bytes).digest('hex');
const read=async path=>JSON.parse(await readFile(path));
const fetchFile=async name=>{
  const u=new URL(name,base);
  assert.ok(u.href.startsWith(base));
  const response=await fetch(u,{redirect:'error'});
  assert.ok(response.ok,name);
  return Buffer.from(await response.arrayBuffer());
};
const metadata=JSON.parse(await fetchFile('checkpoint.json'));
assert.equal(metadata.session,pin);
const handoff=await read(resolve(root,'pretrain/instrument_practice/handoff_levels.json'));
const bank=await fetchFile('instrument.json'),mapping=JSON.parse(bank).keys;
assert.equal(hash(bank),handoff.mapping);
const notes=Object.keys(mapping).map(Number).sort((a,b)=>a-b);
assert.deepEqual(notes,Array.from({length:51},(_,k)=>k+35));
const records=new Set(notes.flatMap(m=>[mapping[m].harpsichord[0],mapping[m].release[0]]));
const files={'instrument.json':hash(bank)};
for(const path of ['audio.js','strings.js','script.js','samples/room.flac',
    ...[...records].sort().map(name=>'samples/'+name+'.mp3')]) {
  const bytes=await fetchFile(path);
  files[path]=hash(bytes);
  if(path.startsWith('samples/')) {
    assert.equal(files[path],hash(await readFile(resolve(site,'public/labs/continuonet',path))),path);
  }
}
for(const [sample,digest] of Object.entries(handoff.samples))
  assert.equal(files['samples/'+sample+'.mp3'],digest);
const earlier=await read(resolve(root,'local/instrument_practice/balance/register/65445/pedal-100.json'));
assert.equal(earlier.session,pin);
for(const path of ['audio.js','strings.js','script.js','instrument.json','samples/room.flac'])
  assert.equal(files[path],earlier.manifest[path],path);
const sr=44100,windowMs=100,hopMs=25,startCenterMs=50,tailMs=1000;
const extension=process.argv.includes('--extension');
const lengthsMs=extension?[7500,10000,12000]:[375,750,1125,1500,2250,3000,5000];
const config={sr,windowMs,hopMs,startCenterMs,tailMs,lengthsMs};
const keys={},verification={};
const started=Date.now();
const browser=await puppeteer.launch({headless:true,pipe:true,executablePath:process.env.CHROME_PATH||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--mute-audio','--disable-background-networking','--disable-extensions',
    '--proxy-server=http://127.0.0.1:1','--proxy-bypass-list=127.0.0.1',
    '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1']});
try {
  const errors=[];
  const page=await browser.newPage();
  const favicon=new URL('/favicon.ico',base).href;
  page.on('request',r=>{if(!r.url().startsWith(base)&&r.url()!==favicon) errors.push(r.url());});
  page.on('pageerror',e=>errors.push(e.message));
  page.on('requestfailed',r=>errors.push(r.url()));
  // A loopback JSON document loads just the installed sampler on demand.
  // No page editor or inference worker participates in this calibration.
  await page.goto(base+'instrument.json',{waitUntil:'domcontentloaded'});
  for(const m of notes) {
    const result=await page.evaluate(async({m,expected,config})=>{
      const {Keyboard}=await import(new URL('audio.js',location.href).href);
      const {sr,windowMs,hopMs,startCenterMs,tailMs,lengthsMs}=config;
      const check=(v,why)=>{if(!v)throw Error(m+': '+why);};
      const close=(x,y)=>Math.abs(x-y)<1e-7;
      const data={},audit={};
      // 25 ms is 1,102.5 frames. Use the same nearest-even rule as the
      // existing full-room analysis with exact integer millisecond starts.
      const frame=ms=>{
        const t=ms*sr/1000;
        return t%1===.5?2*Math.round((t-.5)/2):Math.round(t);
      };
      const db=power=>10*Math.log10(Math.max(power,1e-20));
      const decoded=new Map();
      async function render(ms,probe) {
        const context=new OfflineAudioContext(2,frame(ms+tailMs+windowMs/2),sr);
        const connect=AudioNode.prototype.connect;
        const sends=[];
        if(probe) AudioNode.prototype.connect=function(dest,...args) {
          if(this.context===context && dest instanceof DynamicsCompressorNode) {
            sends.push(this.gain.value);
            connect.call(this,context.destination,...args);
            return dest;
          }
          return connect.call(this,dest,...args);
        };
        let board;
        try {board=new Keyboard(context,'harpsichord');}
        finally {AudioNode.prototype.connect=connect;}
        if(probe) check(sends.length===5,'unexpected send count '+sends.length);
        // Cache the browser's decoded, unmodified native sample buffers
        // across hold lengths only. All filter / delay states are fresh.
        board.buffers=decoded;
        await board.load(new Set([m]),false);
        check(JSON.stringify(board.map[m])===JSON.stringify(expected),'wrong mapping');
        const sources=[],original=board.source;
        board.source=function(name,rate,gain,on,off,tau,bus){
          const buffer=this.ready.get(name);
          check(buffer && buffer.sampleRate===sr && buffer.length>0,'bad source');
          sources.push({name,rate,gain,on,off,tau,length:buffer.length,channels:buffer.numberOfChannels});
          return original.call(this,name,rate,gain,on,off,tau,bus);
        };
        const bus=context.createGain();bus.connect(board.input);
        board.note(m,0,ms/1000,0,bus);
        check(sources.length===2,'coupler or absent release');
        for(const [i,key] of ['harpsichord','release'].entries()) {
          const [name,rate,gain]=expected[key],s=sources[i];
          check(s.name===name&&close(s.rate,rate)&&close(s.gain,(i?.36:1)*10**(gain/20)),key+' sample');
          check(close(s.on,i?ms/1000:0)&&close(s.off,i?0:ms/1000),key+' timing');
          check(i?s.tau===0:s.tau>0,key+' decay');
        }
        const audio=await context.startRendering();
        const ch=[audio.getChannelData(0),audio.getChannelData(1)];
        return {ch,sources,sends,outputGain:board.out.gain.value};
      }
      for(const hold of lengthsMs) {
        const {ch,sources,sends,outputGain}=await render(hold,true);
        const ms=[],dB=[];
        let peak=0;
        const n=frame(windowMs);
        for(let center=startCenterMs;center<=hold+tailMs;center+=hopMs) {
          const lo=frame(center-windowMs/2);
          check(lo+n<=ch[0].length,'incomplete tail');
          let square=0;
          for(let j=lo;j<lo+n;j++) {
            square+=ch[0][j]**2+ch[1][j]**2;
            peak=Math.max(peak,Math.abs(ch[0][j]),Math.abs(ch[1][j]));
          }
          ms.push(center);
          dB.push(db(square/(2*n)));
        }
        check(peak>0&&dB.every(Number.isFinite),'invalid key signal');
        data[hold]={ms,dB};
        const receipt={sources,sends,outputGain,frames:ch[0].length,peak};
        // An unmodified post-compressor stereo render must be aligned
        // with the pre-compressor capture up to shared gain and lookahead.
        if(hold===(lengthsMs.includes(2250)?2250:7500)&&[35,50,57,85].includes(m)) {
          const post=await render(hold,false);
          const offset=264;
          let error=0,sum=0;
          for(let t=offset;t<ch[0].length;t++){
            const a=ch[0][t-offset],b=ch[1][t-offset],x=post.ch[0][t],y=post.ch[1][t];
            const gain=(x*a+y*b)/(a*a+b*b+1e-20);
            error+=(x-gain*a)**2+(y-gain*b)**2;
            sum+=x*x+y*y;
          }
          receipt.postCheck={offset,residualDb:db(error/(2*ch[0].length)),rmsDb:db(sum/(2*ch[0].length))};
          check(receipt.postCheck.residualDb < -100 && receipt.postCheck.rmsDb > -80,'post check');
        }
        audit[hold]=receipt;
      }
      return {data,audit};
    },{m,expected:mapping[m],config});
    for(const n of lengthsMs) {
      const r=result.data[n];
      assert.equal(r.ms.length,r.dB.length);
      assert.equal(r.ms.at(-1),n+tailMs);
      assert.equal(r.ms[0],startCenterMs);
      assert.ok(r.ms.every((v,i)=>v===startCenterMs+i*hopMs));
    }
    keys[m]=result.data;verification[m]=result.audit;
    if(m%5===0) console.log(m,'elapsed',(Date.now()-started)/1000,'s');
  }
  assert.deepEqual(errors,[]);
  assert.equal(JSON.parse(await fetchFile('checkpoint.json')).session,pin);
} finally {await browser.close();}

const body=JSON.stringify({session:pin,...config,keys})+'\n';
const proof={session:pin,...config,files,keysSHA256:hash(body),verification};
await mkdir(local,{recursive:true});
for(const [file,text] of [['keys_audit.json',JSON.stringify(proof)+'\n'],['keys.json',body]]) {
  const path=resolve(local,extension?'long_'+file:file);
  await writeFile(path,text,{flag:'wx'});
}
console.log('Verified',notes.length,'keys',lengthsMs.length,'durations',hash(body));
