// Exercise the composition, button, clock, sampler, pen and local Share in the same lab.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {mkdir, mkdtemp, readFile, writeFile} from 'node:fs/promises';
import {setTimeout as wait} from 'node:timers/promises';
import {createRequire} from 'node:module';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';

const root = fileURLToPath(new URL('../', import.meta.url));
const site = process.env.CONTINUONET_SITE || resolve(root, '../cbassuarez.github.io');
const puppeteer = createRequire(resolve(site, 'package.json'))('puppeteer-core');
const port = Number(process.argv[2] || 8765);
const plainPage = process.argv.includes('--plain');
const origin = `http://127.0.0.1:${port}`, lab = origin + (plainPage ? '/labs/continuonet/' : '/debug/');
const info = await (await fetch(lab + 'checkpoint.json')).json();
const trial = info.entry === 'reader.round022', native = trial || info.entry === 'reader.continuo';
const out = resolve(root, 'local/checkpoint', info.session.slice(0, 12), plainPage ? 'plain' : '.');
await mkdir(out, {recursive:true});
const sorted = arr => [...arr].sort((a,b) => a - b);
const hash = data => createHash('sha256').update(data).digest('hex');
const browser = await puppeteer.launch({
  executablePath: process.env.CHROME_PATH || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  headless: true, args: ['--mute-audio', '--disable-background-networking'],
});

async function test(name, {third = '85n3', instrument = 'harpsichord', seed = 71102, tonic = false,
                           study = 'reference', example = null, join = false} = {}) {
  const page = await browser.newPage(), errors = [], requests = new Set();
  const path = ext => resolve(out, name + '.' + ext);
  page.on('pageerror', e => errors.push(e.message));
  page.on('requestfailed', req => errors.push(req.failure().errorText + ' ' + req.url()));
  page.on('console', msg => { if (['error','warn'].includes(msg.type())) console.warn(msg.text().slice(0, 200)); });
  page.on('request', req => {
    const url = new URL(req.url());
    if (url.protocol.startsWith('http') && url.origin !== origin) errors.push('External request ' + url.href);
    requests.add(url.pathname);
  });
  page.on('response', res => {
    if (res.status() >= 400 && !res.url().endsWith('/favicon.ico')) errors.push(res.status() + ' ' + res.url());
  });
  await page.setViewport({width: 1340, height: 810});
  await page.evaluateOnNewDocument(() => {
    const connect = AudioNode.prototype.connect;
    AudioNode.prototype.connect = function (target, ...args) {
      if (target === this.context.destination) {
        window.tap = this.context.createAnalyser();
        tap.fftSize = 8192;
        tap.smoothingTimeConstant = 0;
        connect.call(this, tap);
      }
      return connect.call(this, target, ...args);
    };
  });
  const score = new URLSearchParams({
    k: tonic ? 'C' : 'Cm', m: '4/4', n: 1, q: tonic ? 78 : 76, i: instrument, r: 'mixed', e: 1,
    t: tonic ? 'auto' : 'micro', c: 'key',
    b: tonic ? 'C3*4 | F3*4 | G3*4 | C3*4' : 'C3*2 F2:6*2 | Ab2:763*2 G2:' + third + '*2',
  });
  if (join) {
    score.set('k', 'C');
    score.set('q', 80);
    score.set('b', 'C3*4 | F3*4 | G3*4 | C3*4 | A2*4 | D3*4 | G2*4 | C3*4');
  }
  const url = lab + '?seed=' + seed + (trial ? '&study=' + study : '') +
    (example ? '&example=' + example : '#' + score);
  console.log(name, url);
  try {
    await page.goto(url);
    await page.waitForFunction(() => !document.documentElement.classList.contains('loading'), {timeout: 30000});
    if (plainPage) assert.equal(await page.$('#local,#checkpoint,#r22'), null);
    else {
      const failure = await page.$eval('#local-error', e => e.textContent);
      assert.ok(!failure, failure);
    }
    await page.evaluate(async () => {
      const {Performance, Keyboard} = await import('./audio.js');
      const add = Performance.prototype.add, play = Keyboard.prototype.note;
      window.scheduled = []; window.frames = [];
      Performance.prototype.add = function (reading, options) {
        window.playing = this;
        window.reading = reading;
        return add.call(this, reading, options);
      };
      Keyboard.prototype.note = function (key, on, off, octave, bus) {
        if (bus === window.playing?.bus) scheduled.push([key, on - playing.start, off - playing.start, octave]);
        return play.call(this, key, on, off, octave, bus);
      };
      const samples = new Float32Array(8192), bins = new Float32Array(4096);
      window.watch = setInterval(() => {
        if (!window.playing || !window.tap || playing.now < 0) return;
        tap.getFloatTimeDomainData(samples);
        tap.getFloatFrequencyData(bins);
        const rms = Math.sqrt(samples.reduce((acc, x) => acc + x*x, 0) / samples.length);
        const band = hz => {
          const i = Math.round(hz * tap.fftSize / tap.context.sampleRate);
          return Math.max(...bins.slice(i-1, i+2));
        };
        frames.push({t: playing.now, rms, Bb: band(444), B: band(464),
          fingers: document.querySelectorAll('#r22 sub').length,
          phase: document.getElementById('r22-result')?.textContent,
          bass: document.querySelector('[data-sounding]')?.dataset.sounding,
          drawn: document.querySelectorAll('#keys-struck [data-key]').length});
      }, 32);
    });
    await page.click('#play');
    await page.waitForSelector(example === 'travel' || join ? '[data-sounding="4"]' : '[data-sounding="3"]', {timeout: 30000});
    await new Promise(r => setTimeout(r, 430));
    await page.screenshot({path: path('png')});
    await page.waitForFunction(() => document.getElementById('during').hidden, {timeout: 35000});
    const data = await page.evaluate(async () => {
      clearInterval(watch);
      const {piece} = await import(document.querySelector('script[src*="script.js"]').src);
      const {midiOf, signature} = await import('./music.js');
      return {reading, scheduled, frames, bass:piece.notes.map(n => midiOf(n, signature(piece.key))),
        keys: [...document.querySelectorAll('#keys-struck [data-key]')].map(n => +n.dataset.key),
        left: [...document.querySelectorAll('#keys-struck [data-hand="L"]')].map(n => +n.dataset.key),
        status:document.getElementById('local-reading')?.textContent,
        workers: (await navigator.serviceWorker.getRegistrations()).length,
        resources:performance.getEntriesByType('resource').map(r => r.name)};
    });
    const {reading, frames, scheduled, bass, keys} = data;
    await writeFile(path('json'), JSON.stringify({info, url, ...data}, null, 2));
    assert.equal(data.workers, 0);
    assert.equal(reading.seed, seed);
    if (!plainPage) {
      assert.equal(reading.input.seed, seed);
      assert.equal(reading.input.instrument, instrument);
      assert.ok(data.status.includes('Seed ' + seed));
    }
    assert.equal(scheduled.length, reading.notes.length);
    const notes = [...reading.notes].sort((a,b) => a[1]-b[1]);
    assert.ok(notes.every((row,i) => row.every((v,j) => Math.abs(v-scheduled[i][j]) < 1e-7)), 'Web Audio schedule');
    assert.deepEqual(sorted(keys.concat(bass)), sorted(notes.map(n => n[0])), 'staff pitches');
    const marks = reading.bass.map((t,i) => frames.find(f => f.bass === String(i))?.t - t);
    assert.ok(marks.every(dt => dt >= -0.02 && dt < .25), 'moving highlight ' + marks);
    assert.ok(frames.some(f => f.drawn > 0 && f.drawn < keys.length), 'progressive engraving');
    const peaks = reading.bass.map((t,i) => Math.max(...frames.filter(f =>
      f.t > t+.12 && f.t < (reading.bass[i+1] ?? reading.length)).map(f => f.rms)));
    assert.ok(peaks.every(rms => rms > .001), 'signal at every bass position');
    const last = frames.filter(f => f.t > reading.bass.at(-1)+.35 && f.t < reading.bass.at(-1)+.9);
    const mean = key => Math.round(last.reduce((s,f) => s+f[key],0)/last.length);
    const result = {name, seed, events:scheduled.length, drawn:keys.length, midi:reading.sha256,
      eventsSHA256:hash(JSON.stringify(notes)), rms:peaks.map(n => +n.toFixed(4)),
      lagMs:marks.map(n => Math.round(n*1000)), Bb:mean('Bb'), B:mean('B')};
    if (join) {
      assert.equal(reading.trace.details.event, 4);
      assert.equal(reading.trace.details.actual.choice, study === 'choose' ? 'breath' : 'near');
      if (study === 'choose') {
        assert.ok(reading.trace.details.actual.gap_ms > 75 && reading.trace.details.actual.gap_ms < 80);
        assert.ok(reading.trace.details.conditional.near > .7);
      }
    } else if (!tonic && !example) {
      assert.deepEqual(bass, [48,41,44,43]);
      const ending = notes.filter(n => n[1] > reading.bass.at(-1)-.1).map(n => n[0] % 12);
      for (const pc of [2, third === '853' ? 10 : 11]) assert.ok(ending.includes(pc), 'arrival ' + ending);
    }
    if (!native) {
      const bytes = await page.evaluate(async () => {
        const data = await (await fetch('./player.zip')).arrayBuffer();
        return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', data)), b => b.toString(16).padStart(2,'0')).join('');
      });
      assert.equal(info.model, bytes);
    } else {
      assert.ok(requests.has('/api/' + info.session));
      assert.ok(![...requests].some(r => r.endsWith('/player.zip')));
    }
    if (plainPage) {
      assert.ok(![...requests].some(p => /\/(trial|checkpoint)\.js$/.test(p)));
      if (trial) assert.equal(reading.entry, 'reader.round022');
      const control = JSON.parse(await readFile(resolve(out, '..', name + '.json'), 'utf8'));
      assert.equal(control.info.session, info.session);
      assert.equal(control.reading.sha256, reading.sha256);
      assert.deepEqual(control.reading.notes, reading.notes);
      assert.deepEqual(control.reading.bass, reading.bass);
      assert.deepEqual(errors, []);
      console.log(result);
      return {...result, url, keys, notes};
    }
    await page.click('#local');
    await page.waitForSelector('#checkpoint:popover-open');
    await new Promise(r => setTimeout(r, 300));
    await page.screenshot({path:path('details.png')});
    const downloadPath = await mkdtemp(resolve(out, name + '-'));
    await page.browserContext().setDownloadBehavior({policy:'allow', downloadPath});
    await page.click('#local-export');
    const filename = await page.$eval('#local-export', a => a.download);
    assert.match(filename, /^continuonet-[a-f0-9]+-\d+\.json$/);
    let exported;
    for (let i=0; i<50 && !exported; i++) {
      await wait(100);
      try { exported = JSON.parse(await readFile(resolve(downloadPath, filename), 'utf8')); }
      catch (e) { if (e.code !== 'ENOENT') throw e; }
    }
    assert.ok(exported, 'event download');
    assert.deepEqual(exported.notes, notes);
    assert.equal(exported.manifest.session, info.session);
    assert.equal(exported.segments[0].midiSHA256, reading.sha256);
    if (trial) {
      const trace = reading.trace;
      assert.equal(trace.mode, study);
      assert.equal(trace.sha256, reading.sha256);
      assert.deepEqual(trace.verified.misses, []);
      assert.equal(trace.meter.length, reading.bass.length);
      assert.equal(trace.meter.at(-1).ending, 'stop');
      assert.ok(frames.some(f => f.fingers >= 2));
      assert.ok(frames.some(f => f.phase?.includes('approach')));
      assert.ok(frames.some(f => f.phase?.includes('arrival')));
      assert.equal(exported.contacts.length, notes.length);
      assert.deepEqual(sorted(data.left),sorted(exported.contacts.flatMap((a,i) =>
        a?.hand === 'L' && !a.bass ? [notes[i][0]] : [])));
      if (!['reference','near'].includes(study)) assert.ok(trace.changed, 'Unchanged requested comparison ' + study);
      if (study === 'cadence') {
        assert.equal(trace.details.approaches[0].degree, third === '853' ? 'v':'V');
        assert.deepEqual(trace.details.approaches[0].faults, []);
      }
      if (example === 'six') assert.equal(trace.meter[0].group, 'compound_duple');
      if (example === 'travel') assert.equal(trace.details.actual.after.length,2);
    }
    await page.keyboard.press('Escape');
    await page.click('#share');
    await page.waitForFunction(() => document.getElementById('link').value.includes('&p='));
    const link = await page.$eval('#link', e => e.value);
    assert.equal(new URL(link).origin, origin);
    assert.deepEqual(errors, []);
    console.log(result);
    return {...result, url, link, keys, notes};
  } catch (err) {
    console.error(errors, await page.evaluate(() => ['status','local-error','local-reading'].map(id => document.getElementById(id)?.textContent)));
    await page.screenshot({path:path('failure.png')});
    throw err;
  } finally { await page.close(); }
}

async function compare() {
  if (process.argv.includes('--choices')) {
    assert.ok(trial);
    const near = await test('near', {study:'near', seed:3, join:true});
    const chosen = await test('choose', {study:'choose', seed:3, join:true});
    assert.equal(near.midi, '0a18e5404d8a10a535a9b52e063378707379932b1b15fe4113f1d2b289eb5e8b');
    assert.equal(chosen.midi, '39740ade6abbaf08ff682003167ce2256dff6a69b6ab36628905136375be2579');
    await writeFile(resolve(out,'choices.json'), JSON.stringify({info, near, chosen},null,2));
    return;
  }
  const study = trial ? 'cadence' : 'reference';
  const results = [await test('major',{study}), await test('minor',{third:'853',study})];
  if (native) {
    const plain = await test('plain', {tonic:true}), ornament = await test('ornament', {tonic:true,seed:71105});
    assert.notDeepEqual(plain.keys, ornament.keys);
    results.push(plain, ornament);
    if (trial) {
      results.push(await test('control'), await test('six',{example:'six'}),
        await test('roll',{example:'roll',study:'rasgueado',seed:71104}),
        await test('travel',{example:'travel',study:'thin',seed:6}));
      assert.notEqual(results[4].midi,results[0].midi);
      assert.notDeepEqual(results[4].keys,results[0].keys);
    }
  } else results.push(await test('organ',{instrument:'organ'}));
  const [a,b] = results;
  assert.notDeepEqual(a.keys,b.keys);
  assert.notEqual(a.eventsSHA256,b.eventsSHA256);
  assert.ok(a.B > a.Bb && b.Bb > b.B, 'arrival spectrum follows the change of third');
  await writeFile(resolve(out,'checks.json'), JSON.stringify({info, results},null,2));
  console.log('Passed', out);
}
try { await compare(); } finally { await browser.close(); }
