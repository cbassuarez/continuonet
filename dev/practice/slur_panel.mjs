// Render the dry signal on each course independently from the issued contacts.
// Run node dev/practice/bow_length.mjs --slur first to pin the two samplers.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile, writeFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';

const root = fileURLToPath(new URL('../../',import.meta.url));
const dir = resolve(root,'local/instrument_practice/bow_slur');
const site = process.env.CONTINUONET_SITE || resolve(root,'../cbassuarez.github.io');
const pup = createRequire(resolve(site,'package.json'))('puppeteer-core');
const sha = x => createHash('sha256').update(x).digest('hex');
const report = JSON.parse(await readFile(resolve(dir,'report.json')));
const file = process.argv[2] || 'issued.json';
assert.ok(/^issued(_fresh)?(_[0-9a-f]{12})?\.json$/.test(file));
const issued = await readFile(resolve(dir,file));
const source = JSON.parse(issued);
assert.equal(source.checkpoint,report.checkpoint);
assert.equal(source.session,report.control);
if(file.startsWith('issued_fresh')) {
  const requests=new Set([...Object.keys(source.readings),...Object.keys(source.misses)]);
  for(const seed of [71107,71128,42017])
    assert.equal([...requests].filter(t=>t.startsWith(seed+'/')).length,17);
  console.log('Unpaired requests',source.misses);
} else for(const r of report.runs) {
  assert.deepEqual(source.readings[r.exercise.name].notes,r.control.fresh.notes);
  assert.equal(r.control.fresh.sha,r.trial.fresh.sha);
}

// The real sampler plays all the contacts leading up to each test. A close
// reversal preceding a slur can affect which part of the sample is sounding.
async function courseTest(readings) {
  const {Strings} = await import('./strings.js');
  const fs=44100;
  const loader=new Strings(new OfflineAudioContext(1,1,fs),'viol');
  await loader.load(new Set(Object.values(readings).flatMap(r=>r.notes.map(n=>n[0]))));
  const rows=[];
  for (const [title,{notes}] of Object.entries(readings)) {
    for (let course=1; course<=6; course++) {
      const line=notes.filter(n=>((n[3]>>1)&7)===course);
      if (line.length<2) continue;
      const c=new OfflineAudioContext(1,Math.ceil((line.at(-1)[2]+.2)*fs),fs);
      const player=Object.assign(new Strings(c,'viol'), {notes:loader.notes,ready:loader.ready});
      const files=line.map(([m,on,off,t])=>player.note(m,on,off,c.destination,t));
      const x=(await c.startRendering()).getChannelData(0);
      function rms(a,b) {
        let power=0;
        const start=Math.round(a*fs), end=Math.round(b*fs);
        for(let j=start;j<end;j++) power+=x[j]**2;
        return 10*Math.log10(power/(end-start)+1e-16);
      }
      for(let i=1;i<line.length;i++) {
        const [m,on,off,t]=line[i], [last,before,end,tag]=line[i-1];
        if(end-before < .15 || off-on < .16) continue;
        const gap=on-end;
        const kind = gap<0 || gap>.035 ? 'separate' :
          t&64 && m!==last && !((t^tag)&1) ? 'slur' : 'other';
        const pre=rms(end-.080,end);
        const body=rms(on+.030, Math.min(on+.140,off-.055));
        const tail=rms(off-.055,off);
        const edge=rms(on,on+.030);
        rows.push({title,course,i,last,m,on,kind,file:files[i],pre,body,tail,edge});
      }
    }
  }
  return rows;
}

async function test(browser,port,session,modules) {
  const base='http://127.0.0.1:'+port+'/labs/continuonet/';
  const info=await (await fetch(base+'checkpoint.json')).json();
  assert.equal(info.session,session);
  assert.equal(info.recordings.viol,modules.bank);
  assert.equal(sha(Buffer.from(await (await fetch(base+'strings.js')).arrayBuffer())),modules['strings.js']);
  const page=await browser.newPage();
  try {
    await page.goto(base+'checkpoint.json');
    return await page.evaluate(courseTest,source.readings);
  } finally {await page.close();}
}

const browser=await pup.launch({headless:true,pipe:true,executablePath:process.env.CHROME_PATH||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--mute-audio','--disable-background-networking','--disable-extensions',
    '--proxy-server=http://127.0.0.1:1','--proxy-bypass-list=127.0.0.1',
    '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1']});
try {
  const before=await test(browser,8859,report.control,report.controlModules);
  const after=await test(browser,8857,report.trial,report.modules);
  assert.equal(before.length,after.length);
  const rows=before.map((a,i)=>{
    const b=after[i];
    for(const k of ['title','course','i','last','m','on','kind','file']) assert.equal(a[k],b[k],k);
    // Offline render summation order can move individual PCM values by one
    // quantization step. Measure unchanged windows within 0.001 dB.
    assert.ok(Math.abs(a.tail-b.tail)<.001,JSON.stringify([a,b]));
    const delta=b.body-a.body;
    if(a.kind!=='slur') assert.ok(Math.abs(delta)<.001,JSON.stringify([a,b]));
    assert.ok(Number.isFinite(delta) && delta < .1 && delta > -3.1);
    return {...a,delta,initial:a.body-a.pre,revised:b.body-b.pre,edgeDelta:b.edge-a.edge,
            preDelta:b.pre-a.pre};
  });
  const stats={};
  for(const kind of ['slur','other','separate']) {
    const group=rows.filter(r=>r.kind===kind);
    const changed=group.filter(r=>Math.abs(r.delta)>.001);
    stats[kind]={n:group.length,changed:changed.length,
      over3:[group.filter(r=>r.initial>3).length,group.filter(r=>r.revised>3).length],
      belowMinus3:[group.filter(r=>r.initial< -3).length,group.filter(r=>r.revised< -3).length],
      worse:group.filter(r=>Math.abs(r.revised)>Math.abs(r.initial)+.1).length,
      lowest:Math.min(...group.map(r=>r.delta))};
  }
  assert.equal(rows.length,Object.values(source.readings).reduce((n,r)=>{
    const prev=new Map();
    for(const [m,a,b,t] of r.notes) {
      const course=(t>>1)&7, earlier=prev.get(course);
      if(earlier && earlier[2]-earlier[1]>=.15 && b-a>=.16) n++;
      prev.set(course,[m,a,b,t]);
    }
    return n;
  },0));
  assert.ok(stats.slur.n>=100 && stats.slur.changed>0);
  console.log(stats);
  const panel={issued:sha(issued),control:report.control,trial:report.trial,
               misses:source.misses||{},stats,rows};
  await writeFile(resolve(dir,file.replace('issued','panel')),JSON.stringify(panel,null,2)+'\n');
} finally {await browser.close();}
