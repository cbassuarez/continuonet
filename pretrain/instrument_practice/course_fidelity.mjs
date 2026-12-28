// Local source-identity probe. No HTTP server, downloads or changes to the actual manifest.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {createRequire} from 'node:module';
import {fileURLToPath} from 'node:url';
import {resolve} from 'node:path';
import {sample, sounding} from '../../dev/practice/strings.js';

const root = fileURLToPath(new URL('../../', import.meta.url));
const site = process.env.CONTINUONET_SITE || resolve(root,'../cbassuarez.github.io');
const puppeteer = createRequire(resolve(site,'package.json'))('puppeteer-core');
const base = resolve(root,'local/instrument_practice/banks/viol');
const bank = JSON.parse(readFileSync(resolve(base,'manifest.json'))).notes;
const rows = JSON.parse(readFileSync(0,'utf8'));
const layers = ['p','mf','f'];
const changes = [], files = {};
const summary = rows.map(([piece,m,a,b,tag],index)=>{
  assert.ok(!(tag & 256));
  const g = {layer:(tag>>4)&3, course:(tag>>1)&7, open:!!(tag&128)};
  const old = sample(bank[m],g);
  const hz = sounding('viol',m,g.course);
  const status = old.course===g.course ? 'direct' : old.recordedCourse ? 'other_course' : 'unknown';
  const layer = layers[g.layer];
  const event = {m,c:g.course,layer,chosen:old.layer,status,file:old.file};
  if (m!==50 || g.course!==4 || status!=='unknown' || b-a<.45 || tag&64) return event;
  const candidate = bank[51].find(r=>r.course===4 && r.fret===3 && !r.open && r.layer===layer);
  if (!candidate || Math.abs(1200*Math.log2(hz/candidate.hz))>100) return event;
  for (const r of [old,candidate]) {
    if (files[r.file]) continue;
    const raw = readFileSync(resolve(base,r.file));
    assert.equal(createHash('sha256').update(raw).digest('hex'),r.sha256);
    files[r.file] = raw.toString('base64');
  }
  changes.push({index,tag,m,hz,duration:b-a,old,candidate});
  event.proposed = candidate.file;
  return event;
});
assert.ok(changes.length);

const player = readFileSync(resolve(root,'dev/practice/strings.js')).toString('base64');
const browser = await puppeteer.launch({headless:true,pipe:true,
  executablePath:process.env.CHROME_PATH || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--mute-audio','--disable-background-networking','--disable-extensions','--host-resolver-rules=MAP * ~NOTFOUND']});
try {
  const page = await browser.newPage();
  await page.setOfflineMode(true);
  const measured = await page.evaluate(async ({player,changes,files})=>{
    const {Strings} = await import('data:text/javascript;base64,'+player);
    const fs = 44100;
    const pcm = new Map();
    const decoder = new OfflineAudioContext(1,fs,fs);
    for (const [file,base64] of Object.entries(files)) {
      const audio = Uint8Array.from(atob(base64),x=>x.charCodeAt(0));
      pcm.set(file,await decoder.decodeAudioData(audio.buffer));
    }
    function stats(x,start,end) {
      let peak=0, power=0;
      for(let j=start;j<end;j++) {
        peak=Math.max(peak,Math.abs(x[j]));
        power+=x[j]*x[j];
      }
      return {rms:Math.sqrt(power/(end-start)),peak};
    }
    // Call the unmodified player method with the chosen row, preserving the
    // original recorded fret. A data URL has no relative path for the loader.
    async function render({m,tag,hz,duration},row) {
      const ctx = new OfflineAudioContext(1,Math.ceil(fs*(duration+1.3)),fs);
      const player = Object.assign(Object.create(Strings.prototype),{
        c:ctx,kind:'viol',ready:pcm,ringing:new WeakMap(),notes:{[m]:[row]}
      });
      const file = player.note(m,0,duration,ctx.destination,tag);
      if(file!==row.file) throw Error('Wrong source');
      const samples = (await ctx.startRendering()).getChannelData(0);
      const n=Math.round(duration*fs);
      return {file,cents:1200*Math.log2(hz/row.hz),rms:stats(samples,0,n).rms,
              onset:stats(samples,0,4410).rms,body:stats(samples,11025,n-4410).rms,
              peak:stats(samples,0,samples.length).peak};
    }
    // A fixed, independent one-second reference isolates the level consequence
    // of using an early part of the stroke rather than the calibrated loop.
    const out = [], controls = new Map();
    for (const e of changes) {
      const key = e.candidate.file;
      if (!controls.has(key)) {
        const fixed={...e,duration:1,tag:e.tag&~1};
        const old=await render(fixed,e.old), candidate=await render(fixed,e.candidate);
        controls.set(key,old.rms/candidate.rms);
      }
      const gain = controls.get(key);
      out.push({index:e.index,old:await render(e,e.old),candidate:await render(e,e.candidate),gain,
                matched:await render(e,{...e.candidate,gain:e.candidate.gain*gain})});
    }
    return out;
  },{player,changes,files});
  process.stdout.write(JSON.stringify({summary,measured}));
} finally {
  await browser.close();
}
