// node dev/check-presets.mjs 8767 [seed] [--mixed]
// Run against a live loopback R022 session. The installed page builds the player inputs.
// This checks the worker contract, independently from Play, rendering and audio checks.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { mkdir, writeFile } from 'node:fs/promises';
import { createRequire } from 'node:module';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../', import.meta.url));
const site = process.env.CONTINUONET_SITE || resolve(root, '../cbassuarez.github.io');
const puppeteer = createRequire(resolve(site, 'package.json'))('puppeteer-core');
const args = process.argv.slice(2), mixed = args.includes('--mixed');
const positional = args.filter(v => v !== '--mixed');
assert.ok(positional.length <= 2, 'Expected port, optional seed and optional --mixed');
const port = Number(positional[0] ?? 8767), seed = Number(positional[1] ?? 71102);
const instruments = mixed ? ['harpsichord'] : ['organ','harpsichord'];
assert.ok(Number.isInteger(port) && port > 0 && port <= 65535);
assert.ok(Number.isInteger(seed) && seed >= 1 && seed <= 999600);
const origin = 'http://127.0.0.1:' + port;
const lab = origin + '/labs/continuonet/';
const directory = resolve(root, 'local/round022/coverage');
const named = ['Descending tetrachord', 'Chromatic lament'];
const digest = bytes => createHash('sha256').update(bytes).digest('hex');
async function localJSON(path) {
  const response = await fetch(lab + path, { redirect: 'error', signal: AbortSignal.timeout(10000) });
  assert.equal(response.status, 200, path);
  return response.json();
}
const [manifest, instrument] = await Promise.all([localJSON('checkpoint.json'), localJSON('instrument.json')]);
assert.match(manifest.session, /^[0-9a-f]{64}$/);
const endpoint = origin + '/api/' + manifest.session;
const reportPath = resolve(directory, manifest.session.slice(0, 12) + '-' + seed + (mixed ? '-mixed' : '') + '.json');
await mkdir(directory, { recursive: true });

async function inputs() {
  const browser = await puppeteer.launch({
    executablePath: process.env.CHROME_PATH || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    headless: true, args: ['--mute-audio', '--disable-background-networking'],
  });
  const errors = [];
  try {
    const page = await browser.newPage();
    page.on('pageerror', e => errors.push(e.message));
    await page.goto(lab, { waitUntil: 'domcontentloaded', timeout: 30000 });
    const cases = await page.evaluate(async (seed, named, mixed, instruments) => {
      const [ui, { PRESETS }, { open }, { body }, { characterOf }] = await Promise.all([
        import(document.querySelector('script[src*="script.js"]').src),
        import('./presets.js'), import('./address.js'), import('./take.js'), import('./character.js'),
      ]);
      const presets = Object.values(PRESETS).flat();
      const menu = new Set(Array.from(document.querySelectorAll('#preset option'), o => o.value));
      if (presets.some(p => !menu.has(p.name))) throw new Error('Preset missing from menu');
      const requests = [];
      const carry = { ornaments:ui.piece.ornaments, old:ui.piece.old, seed:ui.piece.seed };
      // Match the preset change handler. Build an independent piece without triggering
      // read checks, warm-up jobs, auditions or new workers for each selection.
      function selected(p, instrument) {
        const params = new URLSearchParams({ k:p.k, m:p.m, n:p.n ?? 0, s:carry.seed, b:p.b, g:p.g });
        for (const key of ['f','r','q']) if (p[key]) params.set(key,p[key]);
        const piece = { ...open(params), ...carry, instrument };
        if (mixed) {
          // The preset handler resets style choices. Set these after choosing the bass.
          piece.ornaments = true;
          Object.assign(piece.set, { region:'mixed', florid:1 });
        }
        return piece;
      }
      for (const instrument of instruments) {
        for (const p of presets) {
          const of = selected(p, instrument);
          const count = body(of);
          const seconds = of.notes.slice(0,count).reduce((s,n) => s + n.dur,0) * 60 / characterOf(of).bpm;
          let left = of.passes || Infinity;
          // script.js stretch() leads by two notes on opening, then computes an
          // extra round to cover the join. finishUp() uses a separate one-pass job.
          function stretch(phase, length, offset) {
            const rounds = Math.min(left, 8, Math.max(1, Math.ceil(length / seconds)));
            const last = rounds === left, lead = phase === 'opening' && !last;
            const passes = (last || lead) ? rounds : rounds + 1;
            const config = ui.configuration({ of, seed:seed+offset, passes, lead });
            requests.push({name:p.name,phase,rounds,last,count,config});
            left -= rounds;
          }
          stretch('opening',10,0);
          if (named.includes(p.name)) {
            if (left !== Infinity) throw new Error(p.name + ' is no longer endless by default');
            stretch('next',12,100);
            stretch('later',30,200);
            requests.push({name:p.name, phase:'finish', rounds:1, last:true, count,
              config:ui.configuration({of,seed:seed+300,passes:1})});
          }
        }
        if (mixed) continue;
        for (const [name,b,extra] of [
          ['tasto solo','C3*2 G2:t.s.*2 | F2:53*2 C3*2'],
          ['unison','C3*2 G2:unis.*2 | F2:53*2 C3*2'],
          ['optional sixth','C3*2 A2:(6)*2 | G2*2 C3*2'],
          ['written rest','C3*2 r*2 | F3*2 C3*2'],
          ['custom bass','C3*2 F2:6*2 | Ab2:763*2 G2:85n3*2',{k:'Cm',r:'mixed',e:1,t:'micro',c:'key',q:76}],
          ['ornaments off','C3*2 F3*2 | G3*2 C3*2',{o:0}],
        ]) {
          const of = open(new URLSearchParams({k:'C',m:'4/4',s:carry.seed,n:1,i:instrument,b,...extra}));
          const config = ui.configuration({of,seed,passes:1});
          const required = {'tasto solo':'hands',unison:'hands','optional sixth':'light','written rest':'silent'}[name];
          if ((required && !config[required]?.length) || config.text.includes('?') ||
               (name === 'ornaments off' && config.florid !== 0)) throw new Error('Check ' + name + ' fixture');
          requests.push({name, phase:'custom', rounds:1, last:true, count:body(of), config});
        }
      }
      return {requests, names:presets.map(p=>p.name), carry};
    }, seed, named, mixed, instruments);
    assert.deepEqual(errors, []);
    assert.equal(cases.names.length,34,'Preset census changed. Review updated site.');
    assert.equal(new Set(cases.names).size,34);
    assert.ok(named.every(n => cases.names.includes(n)));
    if (mixed) assert.ok(cases.requests.every(({config:c}) =>
      c.school==='continuo' && c.florid===1 && c.instrument==='harpsichord' && c.study),
      'Mixed Florid preset settings did not reach the trial');
    return cases;
  } finally { await browser.close(); }
}

function validate(data, job) {
  const { config, count, rounds, last } = job;
  const { bass, length, notes } = data;
  const tokens = text => (text || '').replaceAll('|',' ').trim().split(/\s+/).filter(Boolean).length;
  assert.equal(tokens(config.text),count,'score body');
  assert.equal(bass.length,count*config.passes + tokens(config.finish),'bass count');
  assert.ok(data.seed>=config.seed && data.seed<config.seed+config.tries,'actual seed outside retries');
  assert.match(data.sha256,/^[a-f0-9]{64}$/);
  assert.ok(length > 0 && Number.isFinite(length) && notes.length > 0,'empty reading');
  assert.ok(bass.every((t,i) => t>=0 && (!i || t>bass[i-1]) && t<length),'bass clock');
  const cut = last ? length : bass[count*rounds];
  assert.ok(Number.isFinite(cut) && cut>0,'missing lookahead cut');
  assert.ok(notes.every(n => n.length===4 && n.every(Number.isFinite) && instrument.keys[n[0]]
    && n[2]>n[1] && (n[3]===0 || n[3]===1)), 'unplayable note');
  if (data.contacts) assert.equal(data.contacts.length,notes.length,'unaligned contacts');
  if (job.phase==='custom') {
    const interior = notes.filter(([,on,off]) => on < bass[2]-.03 && off > bass[1]+.03);
    if (job.name==='written rest') assert.equal(interior.length,0,'sound in rest');
    if (job.name==='tasto solo') assert.ok(interior.length && interior.every(n=>n[0]===43),'upper notes in solo');
    if (job.name==='unison') assert.deepEqual([...new Set(interior.map(n=>n[0]))].sort(),[43,55],'wrong doubling');
  }
  const kept = notes.filter(n => n[1]<cut-.01).length;
  assert.ok(kept>0,'silent segment');
  return {cut,kept};
}

async function perform(job, id) {
  const start = performance.now();
  const payload = JSON.stringify({kind:'realize', id, config:job.config});
  const row = {...job, requestBytes:Buffer.byteLength(payload), requestSHA256:digest(payload)};
  try {
    const response = await fetch(endpoint, { method:'POST', redirect:'error',
      headers:{Origin:origin,'Content-Type':'application/json'}, body:payload, signal:AbortSignal.timeout(60000) });
    const bytes = await response.text();
    row.status = response.status;
    row.responseBytes = Buffer.byteLength(bytes);
    if (!response.ok) throw new Error('HTTP '+response.status);
    const result = JSON.parse(bytes);
    row.entry = result.entry || (result.trace ? manifest.entry : undefined);
    row.routeReason = result.reason;
    row.changed = result.trace?.changed;
    row.decision = result.trace?.details?.reason;
    if (result.error) { row.note=result.note; throw new Error(result.error); }
    Object.assign(row, {actualSeed:result.seed, midi:result.sha256, duration:result.length,
      events:result.notes?.length, positions:result.bass?.length, contacts:result.contacts?.length,
      eventsSHA256:digest(JSON.stringify(result.notes ?? [])), mode:result.trace?.mode});
    Object.assign(row,validate(result,job));
  } catch (e) {
    row.error = String(e.message).slice(0,600);
    console.error(job.config.instrument,job.name,job.phase,row.error);
  }
  row.ms = Math.round(performance.now()-start);
  return row;
}

const {requests, names, carry} = await inputs();
const results = new Array(requests.length);
let cursor = 0, complete = 0;
async function run() {
  while (cursor < requests.length) {
    const i = cursor++;
    results[i] = await perform(requests[i],i+1);
    if (mixed || named.includes(results[i].name)) {
      const r = results[i];
      console.log(r.config.instrument, r.name, r.phase, r.entry, r.routeReason ?? '', r.actualSeed, r.events, r.ms+' ms');
    }
    if (++complete % 10===0) {
      console.log(complete,'/',requests.length);
      await writeFile(reportPath,JSON.stringify({manifest,lab,seed,carry,complete,results},null,2)+'\n');
    }
  }
}
await Promise.all([run(),run()]);
const count = rows => ({passed:rows.filter(r=>!r.error).length,total:rows.length});
const totals = (rows, field) => Object.fromEntries(Object.entries(Object.groupBy(rows,r=>r[field] ?? 'unknown'))
  .map(([k,v])=>[k,v.length]));
const latencies = results.map(r=>r.ms).sort((a,b)=>a-b);
const summary = {all:count(results), openings:count(results.filter(r=>r.phase==='opening')),
  additional:count(results.filter(r=>!['opening','custom'].includes(r.phase))),
  custom:count(results.filter(r=>r.phase==='custom')),
  retries:results.filter(r=>r.actualSeed>r.config.seed).length,
  entries:totals(results,'entry'),
  openingEntries:totals(results.filter(r=>r.phase==='opening'),'entry'),
  fallbacks:totals(results.filter(r=>r.routeReason),'routeReason'),
  medianMs:(latencies[Math.floor((latencies.length-1)/2)]+latencies[Math.floor(latencies.length/2)])/2,
  p95Ms:latencies[Math.ceil(latencies.length*.95)-1],
  maxResponseBytes:Math.max(...results.map(r=>r.responseBytes||0)),
  maxMs:Math.max(...results.map(r=>r.ms)),
  errors:results.filter(r=>r.error).length};
for (const instrument of instruments) {
  const rows = results.filter(r=>r.config.instrument===instrument && r.phase==='opening');
  assert.equal(rows.length,names.length);
  summary[instrument]=count(rows);
}
await writeFile(reportPath,JSON.stringify({manifest,lab,seed,mixed,carry,summary,results},null,2)+'\n');
console.log(summary,reportPath);
if (summary.errors) process.exitCode=1;
