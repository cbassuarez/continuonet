// Offline WebAudio through the same JS and same recorded files as the local player.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {fileURLToPath} from 'node:url';
import {resolve} from 'node:path';
import {mkdir, writeFile} from 'node:fs/promises';

const root=fileURLToPath(new URL('../../',import.meta.url));
const site=process.env.CONTINUONET_SITE || resolve(root,'../cbassuarez.github.io');
const pup=createRequire(resolve(site,'package.json'))('puppeteer-core');
const lab='http://127.0.0.1:'+Number(process.argv[2]||8850)+'/labs/continuonet/';
const info=await (await fetch(lab+'checkpoint.json')).json();
assert.ok(info.practice && info.recordings.viol);
const out=resolve(root,'local/instrument_practice',info.session.slice(0,12));
await mkdir(out,{recursive:true});
const browser=await pup.launch({headless:true,executablePath:process.env.CHROME_PATH||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--mute-audio','--disable-background-networking']});
try {
  const page=await browser.newPage();
  await page.goto(lab+'checkpoint.json');
  const stats=await page.evaluate(async()=>{
    const {Strings,sounding,sample}=await import('./strings.js');
    const sr=44100, keys=Array.from({length:32},(_,i)=>i+38);
    const c=new OfflineAudioContext(1,Math.ceil(70*sr),sr);
    const bank=new Strings(c,'viol');
    await bank.load(keys);
    const sink=c.destination;
    const selected=new Set(), starts=[];
    for (const key of keys) {
      const courses=[62,57,52,48,43,38];
      const course=courses.findIndex(open=>open<=key)+1;
      for (let strength=0; strength<3; strength++) {
        const time=starts.length*.55;
        const tag=course*2+strength*16+128*(courses[course-1]===key);
        selected.add(bank.note(key,time,time+.245,sink,tag));
        starts.push(time);
      }
    }
    const open=bank.note(62,54,55,sink,2+16+128);
    const stopped=bank.note(62,56,57,sink,4+16);
    const held=bank.note(38,59,68,sink,12+16+128);
    const tasto=[];
    for (const key of keys) for (const row of bank.notes[key]) {
      if (row.technique!=='tasto') continue;
      const layer=['p','mf'].indexOf(row.layer);
      const req={course:row.course,open:row.open,layer,tasto:true};
      const ordinary=sample(bank.notes[key],{...req,tasto:false});
      if (layer<0 || !req.course || sample(bank.notes[key],req)!==row ||
          !bank.ready.has(row.file) || ordinary.file===row.file)
        throw Error('Wrong bow position selected');
      let blocked=false;
      try { sample(bank.notes[key],{...req,layer:2}); }
      catch { blocked=true; }
      if (!blocked) throw Error('Invented strong sul tasto');
      tasto.push(row.file);
    }
    const x=(await c.startRendering()).getChannelData(0);
    const rms=(t,d)=>Math.sqrt(x.slice(Math.round(sr*t),Math.round(sr*(t+d)))
      .reduce((acc,v)=>acc+v*v,0)/(sr*d));
    const short=starts.map(t=>rms(t+.04,.16));
    const windows=Array.from({length:81},(_,i)=>rms(59.5+.1*i,.1));
    const openTail=rms(55.09,.15), stoppedTail=rms(57.09,.15);
    // Null out only the second note. Its act of stopping the string must
    // silence the first one, unless it belongs to a different course or bus.
    async function residual(course, separate) {
      const c2=new OfflineAudioContext(1,2*sr,sr);
      const board=new Strings(c2,'viol');
      board.notes=bank.notes;
      for (const r of bank.notes[52]) board.ready.set(r.file,bank.ready.get(r.file));
      for (const r of bank.notes[53]) board.ready.set(r.file,c2.createBuffer(1,6*sr,sr));
      const bus=c2.createGain(); bus.connect(c2.destination);
      board.note(52,0,.8,c2.destination,6+16+128);
      board.note(53,.809,1.2,separate?bus:c2.destination,2*course+16);
      const b=await c2.startRendering();
      return b.getChannelData(0).slice(Math.round(.87*sr),sr).reduce((a,v)=>a+v*v,0);
    }
    const same=await residual(3,false), other=await residual(4,false), distinct=await residual(3,true);
    const muted=new OfflineAudioContext(1,sr,sr);
    const b=new Strings(muted,'viol');
    await b.load([62]);
    for(const buf of b.ready.values()) for(let i=0;i<buf.numberOfChannels;i++) buf.getChannelData(i).fill(0);
    b.note(62,0,.62,muted.destination,2+16+128);
    const control=await muted.startRendering();
    return {same,other,distinct,decoded:bank.ready.size,tasto:new Set(tasto).size,selected:selected.size,short:short.length,minimumShort:Math.min(...short),
      open, stopped, openTail, stoppedTail, held, minimumHeld:Math.min(...windows), final:rms(69.3,.35),
      openHz:sounding('viol',62,1), stoppedHz:sounding('viol',62,2),
      silentControl:control.getChannelData(0).every(v=>v===0),
      peak:x.reduce((p,v)=>Math.max(p,Math.abs(v)),0)};
  });
  console.log(stats);
  assert.equal(stats.decoded,126+stats.tasto);
  assert.ok([0,18].includes(stats.tasto) && stats.selected>=32);
  assert.ok(stats.silentControl);
  assert.ok(stats.same < stats.other*1e-5 && Math.abs(stats.other-stats.distinct)<1e-6);
  assert.notEqual(stats.open,stats.stopped);
  assert.ok(stats.openTail>stats.stoppedTail && stats.stoppedTail>0);
  assert.ok(stats.minimumShort>.001 && stats.minimumHeld>.012 && stats.final<.0001);
  assert.ok(stats.peak<1 && stats.peak>.1);
  await writeFile(resolve(out,'recorded.json'),JSON.stringify({session:info.session,...stats},null,2)+'\n');
} finally {await browser.close();}
