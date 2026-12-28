// node dev/practice/unisson_levels.mjs
// node dev/practice/unisson_levels.mjs 8850 SESSION_PIN
// Isolated recorded strokes before room and compressor. Trial results go
// beside the earlier 8851 reports, which are only read for comparison.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {mkdir,writeFile,readFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';

const root=fileURLToPath(new URL('../../',import.meta.url));
const site=process.env.CONTINUONET_SITE||resolve(root,'../cbassuarez.github.io');
const pup=createRequire(resolve(site,'package.json'))('puppeteer-core');
const port=Number(process.argv[2]||8851),trial=port===8850;
assert.ok([8851,8850].includes(port));
const baseline=resolve(root,'local/instrument_practice/unisson/levels');
const base='http://127.0.0.1:'+port+'/labs/continuonet/';
const controlPin='9e694d52ba34e1373d568c99e270f1c17ee79d7222d9a5e110f80a610a0d0a5f';
const oldStrings='806ed1e36fa86f30ee13657b4e8da57919a7fffd5577e64631c32be33c221352';
const pin=trial?process.argv[3]:controlPin;
assert.match(pin,/^[a-f0-9]{12,64}$/);
const sha=x=>createHash('sha256').update(x).digest('hex');
const sr=44100, tail=2, later=.012, attack=.120;
const groups={calibration:[.75,1.5,3],held:[1,2.25,3.75]};
const layers=['p','mf','f'],pitch=[43,52,57,62];

async function get(path) {
  const response=await fetch(base+path,{redirect:'error'});
  assert.equal(response.status,200,path);
  return Buffer.from(await response.arrayBuffer());
}
const info=JSON.parse(await get('checkpoint.json'));
const session=info.session;
assert.ok(session.startsWith(pin),session);
const out=trial?resolve(baseline,'../levels-8850',session.slice(0,12)):baseline;
const sampler=await get('strings.js'),strings=sha(sampler),bank=sha(await get('recorded/viol/manifest.json'));
const table=trial?await readFile(resolve(root,'pretrain/instrument_practice/unisson_levels.json')):null;
const levels=trial?JSON.parse(table):null,pairs=levels?.pairs;
if(trial) {
  assert.notEqual(strings,oldStrings);
  const source=sampler.toString();
  const helper=await readFile(new URL('./unisson_balance.js',import.meta.url),'utf8');
  const declaration=source.match(/^const unissonLevels = (.+);$/m);
  assert.ok(declaration && source.includes(helper));
  assert.deepEqual(JSON.parse(declaration[1]),pairs);
  const restored=source.replace(declaration[0]+'\n'+helper+'\n','')
    .replace('\n    unissonBalance.call(this, bus, contact, key, tag, on, row);','');
  assert.equal(sha(restored),oldStrings,'unrelated sampler edits');
  assert.equal(levels.bank,bank);
  assert.equal(levels.control,controlPin);
  assert.equal(levels.calibration,sha(await readFile(resolve(baseline,'calibration.json'))));
  assert.deepEqual(Object.keys(pairs).sort(),['43/0','43/1','52/1','57/0','57/1','62/1']);
} else assert.equal(strings,oldStrings);
assert.equal(bank,info.recordings.viol);
assert.equal(bank,'e6c6a02e7756297f3729d46273372a8747df9b5e6d6c311f4dc3e45e87dcb574');

// In the trial, render both submission orders on independent dry buses.
// Send the two courses through the same bus in each paired observation.
async function measure({m,sr,tail,later,attack,groups,layers,pairs}) {
  const {Strings,sounding}=await import('./strings.js');
  const tuning=[62,57,52,48,43,38],high=tuning.indexOf(m)+1;
  const steps=Object.entries(groups).flatMap(([group,durations])=>durations.map(d=>({group,d})));
  const frames=t=>Math.round(sr*t),length=steps.reduce((n,{d})=>n+frames(d+tail),0);
  const width=pairs?4:3,channels=6*width;
  const c=new OfflineAudioContext(channels,length,sr),merge=c.createChannelMerger(channels);
  merge.connect(c.destination);
  const inst=new Strings(c,'viol');
  await inst.load([m]);
  const jobs=[];
  let start=0;
  for(const {group,d} of steps) {
    for(const returning of [0,1]) for(let layer=0;layer<3;layer++) {
      const channel=width*(3*returning+layer);
      const buses=Array.from({length:width},(_,j)=>{
        const bus=c.createGain();
        bus.connect(merge,0,channel+j);
        return bus;
      });
      const sides=[high,high+1].map((course,j)=>{
        const open=!j,tag=2*course+returning+16*layer+128*Number(open);
        const on=start/sr,off=on+d+(open?later:0);
        const file=inst.note(m,on,off,buses[j],tag);
        if(inst.note(m,on,off,buses[2],tag)!==file) throw Error('Inconsistent recording');
        const r=inst.notes[m].find(row=>row.file===file);
        if(r.course!==course || r.recordedCourse!==course || r.fret!==m-tuning[course-1] ||
          (r.open!=null && r.open!==open) || r.technique==='tasto') throw Error(file);
        const rate=sounding('viol',m,course)/r.hz;
        // Full source decay, including the release alignment search margin.
        if((r.seconds-r.release+.1)/rate+later>=tail) throw Error('Short tail for '+file);
        return {file,sha256:r.sha256,tag,course,fret:r.fret,recordedOpen:r.open??null,
          layer:r.layer,sourceDynamic:r.sourceDynamic,rate,gain:r.gain};
      });
      if(sides[0].sha256===sides[1].sha256) throw Error('Duplicate recording');
      if(pairs) for(const j of [1,0]) {
        const on=start/sr,off=on+d+(j?0:later);
        if(inst.note(m,on,off,buses[3],sides[j].tag)!==sides[j].file) throw Error('Order changed file');
      }
      const key=m+'/'+layer,selected=pairs?.[key];
      const exact=sides.every(r=>r.layer===layers[layer]);
      if(selected && (!exact || selected.hashes[0]!==sides[1].sha256 ||
         selected.hashes[1]!==sides[0].sha256)) throw Error('Wrong samples '+key);
      jobs.push({group,d,channel,start,layer,direction:returning?'return':'push',sides,selected});
    }
    start+=frames(d+tail);
  }
  const result=await c.startRendering(),db=x=>x>0?20*Math.log10(x):null;
  function stats(data,a,b) {
    let peak=0,power=0;
    for(let i=a;i<b;i++) {
      const x=data[i];
      peak=Math.max(peak,Math.abs(x));
      power+=x*x;
    }
    return {rmsDb:db(Math.sqrt(power/(b-a))),peakDb:db(peak),peak};
  }
  return jobs.map(({group,d,channel,start,layer,direction,sides,selected})=>{
    const stop=frames(d),end=frames(d+later),n=frames(d+tail);
    const [o,s,p]=[0,1,2].map(j=>result.getChannelData(channel+j).subarray(start,start+n));
    const reverse=pairs?result.getChannelData(channel+3).subarray(start,start+n):p;
    const opened=selected?.opened??1,stopped=selected?.stopped??1;
    let linearError=0,orderError=0;
    for(let i=0;i<n;i++) {
      linearError=Math.max(linearError,Math.abs(o[i]*opened+s[i]*stopped-p[i]));
      orderError=Math.max(orderError,Math.abs(reverse[i]-p[i]));
      if(i>=n-frames(.025) && (o[i] || s[i] || p[i])) throw Error('Tail cut');
    }
    if(!(linearError<1e-6 && orderError<1e-6))
      throw Error(JSON.stringify({m,d,direction,layer,opened,stopped,linearError,orderError}));
    const windows={attack:[0,frames(attack)],body:[frames(attack),stop],common:[0,stop],
      whole:[0,end],decay:[end,end+frames(.15)],complete:[0,n]};
    const measurements={};
    for(const [name,[a,b]] of Object.entries(windows))
      measurements[name]={open:stats(o,a,b),stopped:stats(s,a,b),pair:stats(p,a,b)};
    return {m,group,seconds:d,direction,layer:layers[layer],open:sides[0],stopped:sides[1],
      sharedLayer:sides.every(r=>r.layer===layers[layer]),linearError,measurements,
      ...(pairs?{gains:{opened,stopped},calibrated:!!selected,orderError}:{})};
  });
}

function contrast(row,other,part) {
  const result={};
  for(const [name,{open}] of Object.entries(row.measurements)) {
    const y=other.measurements[name][part];
    result[name]={rmsDb:y.rmsDb-open.rmsDb,peakDb:y.peakDb-open.peakDb,peak:y.peak};
  }
  return result;
}
function range(values) {
  const v=[...values].sort((a,b)=>a-b);
  return {min:v[0],median:(v[Math.floor((v.length-1)/2)]+v[Math.floor(v.length/2)])/2,max:v.at(-1)};
}
function summarize(rows) {
  const result=[];
  for(const m of pitch) for(const layer of layers) for(const choice of ['same','lower']) {
    const set=rows.filter(r=>r.m===m && r.layer===layer && r[choice]);
    if(!set.length) continue;
    const summary={m,layer,choice,shared:set[0].sharedLayer,
      pairShared:choice==='same'?set[0].sharedLayer:set[0].lowerSharedLayer};
    for(const k of ['attack','body','common','whole','decay','complete'])
      summary[k]={rmsDb:range(set.map(r=>r[choice][k].rmsDb)),
        peakDb:range(set.map(r=>r[choice][k].peakDb)),maxPeak:Math.max(...set.map(r=>r[choice][k].peak))};
    result.push(summary);
  }
  return result;
}

// Reconstruct the expected power including correlation using the old dry
// measurements. This is independent of the sample-by-sample sum above.
async function verify(group,rows) {
  const bytes=await readFile(resolve(baseline,group+'.json'));
  const old=JSON.parse(bytes);
  assert.equal(old.session,controlPin);
  assert.equal(old.strings,oldStrings);
  assert.equal(old.bank,bank);
  assert.equal(old.rows.length,rows.length);
  assert.deepEqual(old.durations,groups[group]);
  let soloDrift=0,forecastError=0,unmatchedDrift=0,maxPeak=0;
  const before=[],after=[];
  for(const [i,row] of rows.entries()) {
    const prior=old.rows[i];
    for(const k of ['m','seconds','layer','direction','open','stopped','sharedLayer'])
      assert.deepEqual(prior[k],row[k],k);
    assert.equal(row.calibrated,row.sharedLayer);
    const {opened:a,stopped:b}=row.gains;
    const deltas={};
    for(const [name,live] of Object.entries(row.measurements)) {
      const raw=prior.measurements[name];
      for(const side of ['open','stopped']) for(const k of ['peakDb','rmsDb'])
        soloDrift=Math.max(soloDrift,Math.abs(raw[side][k]-live[side][k]));
      if(!row.calibrated) for(const k of ['peakDb','rmsDb'])
        unmatchedDrift=Math.max(unmatchedDrift,Math.abs(raw.pair[k]-live.pair[k]));
      const power=part=>10**(raw[part].rmsDb/10);
      const forecast=10*Math.log10(a*a*power('open')+b*b*power('stopped')+
        a*b*(power('pair')-power('open')-power('stopped')));
      forecastError=Math.max(forecastError,Math.abs(forecast-live.pair.rmsDb));
      deltas[name]={before:prior.same[name].rmsDb,after:row.same[name].rmsDb,
        forecast,observed:live.pair.rmsDb};
    }
    row.check=deltas;
    if(row.calibrated) {
      before.push(prior.same.body.rmsDb);
      after.push(row.same.body.rmsDb);
      maxPeak=Math.max(maxPeak,row.same.complete.peak);
    }
  }
  assert.equal(after.length,36);
  assert.ok(Math.max(soloDrift,forecastError,unmatchedDrift)<.001,
    JSON.stringify({soloDrift,forecastError,unmatchedDrift}));
  assert.ok(maxPeak<1);
  const rmse=xs=>Math.sqrt(xs.reduce((a,v)=>a+(v-1)**2,0)/xs.length);
  return {control:sha(bytes),table:sha(table),calibrated:after.length,
    unchanged:rows.length-after.length,soloDrift,forecastError,unmatchedDrift,maxPeak,
    linearError:Math.max(...rows.map(r=>r.linearError)),orderError:Math.max(...rows.map(r=>r.orderError)),
    body:{before:range(before),after:range(after),beforeRMSE:rmse(before),afterRMSE:rmse(after)}};
}

const browser=await pup.launch({headless:true,pipe:true,executablePath:process.env.CHROME_PATH||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--mute-audio','--disable-background-networking','--disable-extensions',
    '--proxy-server=http://127.0.0.1:1','--proxy-bypass-list=127.0.0.1',
    '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1']});
const measurements=[];
try {
  for(const m of pitch) {
    const page=await browser.newPage();
    try {
      await page.goto(base+'checkpoint.json');
      const rows=await page.evaluate(measure,{m,sr,tail,later,attack,groups,layers,pairs});
      assert.equal(rows.length,36);
      for(const r of rows) {
        const lower=rows.find(x=>x.seconds===r.seconds && x.direction===r.direction &&
          layers.indexOf(x.layer)===layers.indexOf(r.layer)-1);
        r.stoppedVsOpen=contrast(r,r,'stopped');
        r.same=contrast(r,r,'pair');
        if(lower) {
          r.lower=contrast(r,lower,'pair');
          r.lowerSharedLayer=lower.sharedLayer;
        }
      }
      measurements.push(...rows);
      console.log('Completed pitch',m);
    } finally {await page.close();}
  }
} finally {await browser.close();}
for(const [file,hash] of new Map(measurements.flatMap(r=>[r.open,r.stopped]).map(s=>[s.file,s.sha256])))
  assert.equal(sha(await get('recorded/viol/'+file)),hash);
assert.equal(JSON.parse(await get('checkpoint.json')).session,session);
await mkdir(out,{recursive:true});
for(const group of Object.keys(groups)) {
  const rows=measurements.filter(r=>r.group===group),summary=summarize(rows);
  const report={session,strings,bank,sr,tail,later,attack,group,durations:groups[group],
    relativeTo:'open course at requested layer, same bow and time window',summary,rows};
  if(trial) {
    report.verification=await verify(group,rows);
    console.log(group,report.verification);
  }
  await writeFile(resolve(out,group+'.json'),JSON.stringify(report,null,2)+'\n',{flag:'wx'});
  console.log(group,'shared layers, equal and one-lower body dB, actual peak');
  for(const s of summary.filter(r=>r.shared))
    console.log(s.m,s.layer,s.choice,s.pairShared,Object.values(s.body.rmsDb).map(x=>x.toFixed(2)),
      s.complete.maxPeak.toFixed(3));
}
