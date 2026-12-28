// Listen through the same browser modules that Play uses. No external instruments or network.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {fileURLToPath} from 'node:url';
import {resolve} from 'node:path';
import {mkdir, readFile, writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';

const root=fileURLToPath(new URL('../../',import.meta.url));
const site=process.env.CONTINUONET_SITE || resolve(root,'../cbassuarez.github.io');
const pup=createRequire(resolve(site,'package.json'))('puppeteer-core');
const port=Number(process.argv[2]||8850);
const stringsOnly=process.argv[3]==='--viol';
const returns=process.argv[3]==='--returns';
const pedal=process.argv[3]==='--pedal';
const lab='http://127.0.0.1:'+port+'/labs/continuonet/';
const info=await (await fetch(lab+'checkpoint.json')).json();
assert.ok(info.practice);
const out=resolve(root,'local/instrument_practice',info.session.slice(0,12));
await mkdir(out,{recursive:true});
const browser=await pup.launch({headless:true,executablePath:process.env.CHROME_PATH||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--mute-audio','--disable-background-networking']});
const sr=44100;
const report={session:info.session,checkpoint:info.checkpoint,exercises:{},presets:{},errors:[]};
const fail=msg=>{console.error(msg);report.errors.push(String(msg));};

async function play(page,instrument,name,seed=42017,character=seed) {
  const params=new URLSearchParams({k:'C',b:'C3*2 G2*2 | A2*1 F2*1 G2*2 | C3*4',m:'4/4',q:80,n:1,e:1,
                                    i:instrument,g:'air',r:'french',s:character});
  // A fragment-only navigation would leave the previous audio probes installed.
  await page.goto(lab+'?seed='+seed+'&test='+encodeURIComponent(instrument+'-'+(name||''))+'#'+params,{timeout:90000});
  await page.waitForSelector('html:not(.loading) #preset',{timeout:90000});
  const enabled=await page.$$eval('#instrument option',rows=>rows.filter(r=>!r.disabled).map(r=>r.value));
  assert.deepEqual(enabled.sort(),['harpsichord','organ',...Object.keys(info.recordings)].sort());
  assert.equal(await page.$$eval('#instrument option',rows=>rows.length),3);
  if(name) await page.select('#preset',name);
  assert.equal(await page.$eval('#instrument',s=>s.value),instrument);
  await page.evaluate(async()=>{
    const {Performance,Keyboard}=await import('./audio.js');
    const add=Performance.prototype.add,note=Keyboard.prototype.note;
    window.strikes=[];
    window.recorded=[];
    Keyboard.prototype.note=function(m,a,b,k,...rest){
      if(window.startAt!==undefined) strikes.push([m,a-startAt,b-startAt,k]);
      const file=note.call(this,m,a,b,k,...rest);
      if (this.strings) window.recorded.push(file);
      return file;
    };
    Performance.prototype.add=function(r,...p){
      window.startAt=this.start;
      const ret=add.call(this,r,...p);
      window.captured={notes:structuredClone(this.notes),bass:this.bass.map(b=>b[0]),length:this.length,
                       trace:r.trace,sha:r.sha256,closed:this.closed};
      return ret;
    };
  });
  await page.click('#play');
  await page.waitForFunction(()=>window.captured && strikes.length && document.querySelector('[data-sounding]'),{timeout:180000});
  const result=await page.evaluate(()=>({...captured,strikes:window.strikes,recorded:window.recorded,source:document.querySelector('#preset-source').href}));
  assert.ok(result.closed);
  assert.ok(result.notes.every(([m,a,b])=>a>=0 && a<b && b<=result.length+.001));
  for(const [j,[m,on,off]] of result.strikes.entries()) {
    const n=result.notes[j];
    assert.equal(n[3],result.strikes[j][3]);
    assert.ok(n[0]===m && Math.abs(on-n[1])<1e-7 && Math.abs(off-n[2])<1e-7,JSON.stringify({j,n,m,on,off}));
  }
  if (info.recordings[instrument]) {
    assert.ok(result.recorded.length>0 && result.recorded.every(f=>f.endsWith('.flac')));
    const saved=await page.evaluate(async()=>{
      const {pack,unpack}=await import('./take.js');
      const {open}=await import('./address.js');
      const piece=open(new URLSearchParams(location.hash.slice(1)));
      const take={...captured,rounds:1};
      const corrupt=structuredClone(take);
      corrupt.notes[0][3]^=128;
      if (unpack(pack(corrupt),piece)) throw Error('Invalid open string flag accepted');
      corrupt.notes=take.notes.concat([take.notes[0]]);
      if (unpack(pack(corrupt),piece)) throw Error('Two simultaneous stops on one course');
      return unpack(pack(take),piece)?.notes;
    });
    assert.deepEqual(saved.map(n=>[n[0],n[3]]),result.notes.map(n=>[n[0],n[3]]));
    for(const [i,n] of saved.entries()) assert.ok(Math.abs(n[1]-result.notes[i][1])<.00251 && Math.abs(n[2]-result.notes[i][2])<.00251);
  }
  await page.screenshot({path:resolve(out,(pedal ? 'Leonarda-'+instrument : returns ? 'response-'+instrument+'-'+name :
    name && stringsOnly ? 'viol-'+name : name||instrument)+'.png')});
  await page.click('#stop');
  return result;
}

async function render(page,result,instrument,base=false,label=instrument) {
  const {stats,encoded}=await page.evaluate(async({notes,length,instrument,base,sr})=>{
    const {Keyboard}=await import(base?'./baseline.js':'./audio.js');
    const c=new OfflineAudioContext(2,Math.ceil(sr*(length+1.6)),sr);
    const board=new Keyboard(c,instrument);
    await board.load(new Set(notes.map(n=>n[0])),notes.some(n=>n[3]));
    for(const n of notes) board.note(...n);
    const b=await c.startRendering();
    const pcm=new Int16Array(2*b.length);
    let peak=0,power=0,tail=0,side=0,bright=0;
    for(let i=0;i<b.length;i++) {
      for(let ch=0;ch<2;ch++) {
        const a=b.getChannelData(ch),x=a[i];
        peak=Math.max(peak,Math.abs(x));
        power+=x*x;
        if(i>=sr*length) tail+=x*x;
        if(i>0) bright+=(x-a[i-1])**2;
        pcm[2*i+ch]=Math.round(Math.max(-1,Math.min(1,x))*32767);
      }
      side+=(b.getChannelData(0)[i]-b.getChannelData(1)[i])**2;
    }
    const db=x=>10*Math.log10(x);
    const bytes=new Uint8Array(pcm.buffer);
    let binary='';
    for(let i=0;i<bytes.length;i+=16384) binary+=String.fromCharCode(...bytes.subarray(i,i+16384));
    return {stats:{peak,dbRMS:db(power/pcm.length),tailDb:db(tail/(sr*3.2)),sideDb:db(side/power),
      differenceDb:db(bright/power)},encoded:btoa(binary)};
  },{notes:result.notes,length:result.length,instrument,base,sr});
  assert.ok(stats.peak<1 && stats.peak>.001 && Object.values(stats).every(Number.isFinite),JSON.stringify(stats));
  const bytes=Buffer.from(encoded,'base64'),header=Buffer.alloc(44);
  header.write('RIFF');header.writeUInt32LE(bytes.length+36,4);header.write('WAVEfmt ',8);
  header.writeUInt32LE(16,16);header.writeUInt16LE(1,20);header.writeUInt16LE(2,22);
  header.writeUInt32LE(sr,24);header.writeUInt32LE(sr*4,28);header.writeUInt16LE(4,32);
  header.writeUInt16LE(16,34);header.write('data',36);header.writeUInt32LE(bytes.length,40);
  const wav=Buffer.concat([header,bytes]);
  await writeFile(resolve(out,label+(base?'-before':'')+'.wav'),wav);
  return {...stats,sha256:createHash('sha256').update(wav).digest('hex')};
}

// Replay the surrounding phrase twice. Change only the specified contacts
// in the control and use precisely the same samples, hall and compressor.
async function compare(page,kind,r,start,stop,control,label) {
  const lo=Math.max(0,start-3.5),hi=Math.min(r.length,stop+2.5);
  const trial=r.notes.filter(n=>n[1]>=lo && n[1]<hi);
  const plain=control.filter(n=>n[1]>=lo && n[1]<hi);
  const offset=Math.min(trial[0][1],plain[0][1]);
  const end=Math.max(hi,...trial.concat(plain).map(n=>n[2]));
  const sample=async(notes,id)=>{
    const stats=await render(page,{length:end-offset,
      notes:notes.map(([m,a,b,k])=>[m,a-offset,b-offset,k])},kind,false,id);
    const pcm=await readFile(resolve(out,id+'.wav'));
    return [stats,pcm.subarray(44)];
  };
  const [voice,a]=await sample(trial,label);
  const [baseline,b]=await sample(plain,label+'-control');
  assert.equal(a.length,b.length);
  const edge=Math.floor((start-offset)*sr)*4;
  let signal=0, delta=0, first;
  for(let i=0;i<a.length;i+=2) {
    const x=a.readInt16LE(i),y=b.readInt16LE(i);
    if(Math.abs(x-y)>1 && first==null)first=Math.floor(i/4)/sr;
    if(i>=edge && i<edge+4*sr*(stop-start+.3)){
      signal+=x*x; delta+=(x-y)**2;
    }
  }
  const relativeDb=10*Math.log10(delta/signal);
  assert.ok(first>=start-offset-.002 && first<stop-offset+.08 &&
    Number.isFinite(relativeDb) && relativeDb>-50,JSON.stringify({label,first,offset,start,stop,relativeDb}));
  report.presets[label]={start,stop,offset,first,relativeDb,voice,baseline};
  console.log(label,{start,first,relativeDb});
}

async function responses(page) {
  const viol=await play(page,'viol','Allemanda',71102);
  const color=viol.notes.find(n=>n[3]&256);
  assert.ok(color,'no fingerboard stroke');
  const normal=viol.notes.map(n=>n===color?[...n.slice(0,3),n[3]&~256]:n);
  await compare(page,'viol',viol,color[1],color[2],normal,'Allemanda-bow');
  const sarabanda=await play(page,'viol','Sarabanda',71102);
  const grip=sarabanda.trace.grips.find(g=>g.event===68);
  assert.deepEqual(grip.shape,[[4,4]]);
  const stopped=sarabanda.notes.find(n=>n[0]===52 && Math.abs(n[1]-grip.strokes[0].on)<1.e-6);
  assert.ok(stopped,'no scheduled E on the fourth string');
  assert.equal((stopped[3]>>1)&7,4);
  const open=sarabanda.notes.map(n=>n===stopped?[...n.slice(0,3),(n[3]&~(14|64))+6+128]:n);
  await compare(page,'viol',sarabanda,stopped[1],stopped[2],open,'Sarabanda-string');
  const figure=sarabanda.trace.grips.find(g=>g.division?.kind==='return');
  const {on,back,pitch}=figure.division;
  const i=sarabanda.notes.findIndex(n=>n[0]===pitch && Math.abs(n[1]-on)<1.e-6);
  const sustained=structuredClone(sarabanda.notes);
  assert.ok(i>0 && Math.abs(sustained[i+1][1]-back)<1.e-6 && sustained[i-1][0]===sustained[i+1][0]);
  sustained[i-1][2]=sustained[i+1][2];
  sustained.splice(i,2);
  await compare(page,'viol',sarabanda,sustained[i-1][1],sustained[i-1][2],sustained,'Sarabanda-division');
  // R115 hears the pickup on the Rondeau's refrain. Its returning division
  // leaves the manual alone. Gavotta B instead has a lift and a low answer.
  const [name,seed]=info.upbeat ? ['Gavotta',71102] : ['Rondeau',71103];
  const organ=await play(page,'organ',name,seed);
  const section=organ.trace.sections.at(-1);
  assert.equal(section.label,info.upbeat ? 'B' : 'A');
  const origin=organ.bass[section.first];
  const pipes=organ.notes.filter(n=>n[3] && n[1]>=origin);
  assert.equal(pipes.length,section.organ.added);
  assert.equal(pipes.length,info.upbeat ? 11 : 19);
  const label=name+'-manual',start=pipes[0][1],stop=Math.max(...pipes.map(n=>n[2]));
  if(info.upbeat) {
    const statement=organ.trace.sections.at(-2);
    assert.equal(statement.label,section.label);
    assert.equal(section.previous,1);
    assert.equal(section.phase,2);
    assert.deepEqual(section.organ.previous,statement.played);
    assert.ok(section.organ.entry_ms>=73 && pipes.every(n=>n[3]===1));
    assert.ok(Math.abs(start-origin-section.organ.start)<1e-6 && Math.abs(stop-origin-section.organ.stop)<1e-6);
  }
  const basic=organ.notes.map(n=>pipes.includes(n)?[...n.slice(0,3),0]:n);
  await compare(page,'organ',organ,start,stop,basic,label);
  if(info.upbeat) report.presets[label].registration={seed,origin,section};
}

try {
  const page=await browser.newPage();
  page.on('pageerror',fail);
  page.on('console',m=>{if(m.type()==='error')console.warn(m.text())});
  page.on('requestfailed',r=>{if(r.failure()?.errorText!=='net::ERR_ABORTED') console.warn(r.url(),r.failure())});
  await page.setViewport({width:1440,height:900});
  if(pedal) {
    for (const instrument of ['harpsichord','organ']) {
      const r=await play(page,instrument,'Isabella Leonarda, Sonata duodecima',71111,71102);
      const {notes,bass,length,sha}=r;
      const voice=await render(page,r,instrument,false,'Leonarda-'+instrument);
      const url=page.url().replace(/&test=[^#]+/,'');
      assert.ok(sha && url.includes('seed=71111'));
      report.presets[instrument]={notes,bass,length,sha,voice,url};
      console.log(instrument,sha,bass.length,notes.length,url);
    }
  }
  if(returns) await responses(page);
  for(const instrument of stringsOnly || returns || pedal ? [] : [...Object.keys(info.recordings),'harpsichord','organ']) {
    const r=await play(page,instrument);
    const summary={notes:r.notes.length,strikes:r.strikes.length,bass:r.bass.length,duration:r.length};
    assert.equal(summary.bass,6);
    if(r.trace?.grips) {
      assert.equal(r.trace.instrument,instrument);
      assert.equal(r.trace.grips.length,6);
      summary.files=r.recorded;
      summary.divisions=r.trace.grips.filter(g=>g.division).length;
    } else summary.before=await render(page,r,instrument,true);
    summary.audio=await render(page,r,instrument);
    if(summary.before) assert.notEqual(summary.before.sha256,summary.audio.sha256);
    console.log(instrument,summary);
    report.exercises[instrument]=summary;
  }
  const tests = returns || pedal ? [] : stringsOnly ? ['Rondeau','Siciliana',...process.argv.slice(4)]
                            : ['Menuet','Rondeau',...process.argv.slice(3)];
  for(const name of tests) {
    const r=await play(page,stringsOnly?'viol':'harpsichord',name);
    assert.match(r.source,/^https:/);
    const letters=r.trace?.sections?.map(s=>s.label).join('');
    if(name==='Menuet' || name==='Siciliana')assert.equal(letters,'AABB');
    if(name==='Rondeau')assert.equal(letters,'ABACA');
    report.presets[name]={notes:r.notes.length,bass:r.bass.length,letters,history:r.trace?.sections?.map(s=>s.previous),
                          duration:r.length,strikes:r.strikes.length};
    if(stringsOnly) {
      assert.equal(r.trace.instrument,'viol');
      const grips=r.trace.grips;
      assert.ok(grips.length>=r.bass.length);
      Object.assign(report.presets[name],{
        attacksByLayer:[0,1,2].map(layer=>r.notes.filter(n=>((n[3]>>4)&3)===layer).length),
        reBows:grips.reduce((n,g)=>n+g.strokes.length-1,0),
        slurs:grips.filter(g=>g.slur).length,
        doubleStops:grips.filter(g=>g.shape.length===2).length,
        divisions:grips.filter(g=>g.division).length,
        voice:await render(page,r,'viol',false,'viol-'+name),
      });
    }
    console.log(name,report.presets[name]);
  }
  assert.deepEqual(report.errors,[]);
} finally {
  await writeFile(resolve(out,pedal?'pedal.json':returns?'responses.json':stringsOnly?'bowed.json':'browser.json'),JSON.stringify(report,null,2)+'\n');
  await browser.close();
}
