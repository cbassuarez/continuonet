// node dev/practice/courante_test.mjs 8856
// Let the real audio clock run through all four strains in muted headless Chrome.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {fileURLToPath} from 'node:url';
import {resolve} from 'node:path';

const root = fileURLToPath(new URL('../../', import.meta.url));
const site = process.env.CONTINUONET_SITE || resolve(root, '../cbassuarez.github.io');
const puppeteer = createRequire(resolve(site, 'package.json'))('puppeteer-core');
const port = Number(process.argv[2]);
assert.ok(Number.isInteger(port) && port >= 8850 && port <= 8859, 'Pass the local practice port');
const origin = 'http://127.0.0.1:' + port;
const lab = origin + '/labs/continuonet/';
const info = await (await fetch(lab + 'checkpoint.json', {redirect: 'error'})).json();
assert.ok(info.practice && info.upbeat);
const seed = 71102;
const browser = await puppeteer.launch({
  headless: true, pipe: true,
  executablePath: process.env.CHROME_PATH || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args: ['--mute-audio', '--disable-background-networking', '--disable-extensions',
         '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1'],
});
try {
  const page = await browser.newPage();
  const errors = [];
  page.on('pageerror', err => { errors.push(String(err)); console.error(err); });
  page.on('requestfailed', r => {
    if (r.failure()?.errorText !== 'net::ERR_ABORTED') console.error(r.url(), r.failure());
  });
  page.on('request', r => {
    const url = new URL(r.url());
    if (url.origin !== origin && url.protocol !== 'data:') errors.push('Unexpected request ' + r.url());
  });
  await page.setViewport({width: 1440, height: 900});
  // Modern notation exposes the bar strokes as SVG rectangles.
  const initial = new URLSearchParams({k: 'C', m: '4/4', b: 'C3*4', n: 1,
                                       i: 'harpsichord', h: 0, s: seed});
  console.log('Loading local session', info.session.slice(0, 12));
  await page.goto(lab + '?seed=' + seed + '#' + initial, {timeout: 90000, waitUntil: 'domcontentloaded'});
  await page.waitForSelector('html:not(.loading) #preset', {timeout: 90000});
  const names = await page.$$eval('#preset option', options => options.map(x => x.value));
  assert.equal(names.filter(x => x === 'Courante').length, 1);
  assert.equal(names[names.indexOf('Courante') - 1], 'Corrente');
  await page.select('#preset', 'Courante');
  await page.waitForSelector('#preset-source:not([hidden])', {visible: true});
  const ui = await page.evaluate(async () => {
    const {SPACE} = await import('./staff.js');
    const get = id => document.getElementById(id);
    const link = get('preset-source');
    const columns = [...get('staff').querySelectorAll('[data-note]')];
    const bars = columns.filter(c => [...c.querySelectorAll(':scope > rect')].some(r =>
      r.height.baseVal.value === 4 * SPACE && r.width.baseVal.value < SPACE / 4));
    return {
      selection: ['preset', 'meter', 'key', 'passes', 'instrument'].map(id => get(id).value),
      credit: get('status').value, source: link.textContent, label: link.ariaLabel, href: link.href,
      columns: columns.length, bars: bars.map(x => Number(x.dataset.note)),
      text: new URLSearchParams(location.hash.slice(1)).get('b'),
    };
  });
  assert.deepEqual(ui.selection, ['Courante', '3/2', 'Gm', '1', 'harpsichord']);
  assert.match(ui.credit, /A\sA\sB\sB.*Original study/);
  assert.equal(ui.source, 'Model');
  assert.match(ui.label, /^Model for Courante\..*Élisabeth Jacquet de La Guerre.*1687/);
  assert.equal(ui.href, 'https://imslp.org/wiki/Pieces_de_clavecin,_1687_(Jacquet_de_La_Guerre,_Elisabeth)');
  assert.equal(ui.columns, 98);
  const bars = ui.text.split(' | ');
  const tokens = bars.flatMap(b => b.split(' '));
  assert.equal(tokens.length, 98);
  const boundaries = [];
  let at = 0;
  for (const [i, bar] of bars.entries()) {
    const events = bar.split(' ');
    const duration = events.reduce((q, word) => q + Number(word.split('*')[1]), 0);
    assert.equal(duration, i === 0 ? 1 : i === 32 ? 5 : 6);
    at += events.length;
    if (i < 32) boundaries.push(at - 1);
  }
  assert.equal(bars.length, 33);
  assert.deepEqual(ui.bars, boundaries);
  assert.deepEqual([0, 25, 50, 74].map(i => tokens[i]), ['D3:#*1', 'D3:#*1', 'F3*1', 'F3*1']);
  assert.deepEqual(tokens.slice(0, 25), tokens.slice(25, 50));
  assert.deepEqual(tokens.slice(50, 74), tokens.slice(74));
  console.log(info.session.slice(0, 12), ui.selection, ui.source, ui.bars.length, 'written barlines');

  await page.evaluate(async () => {
    const {Performance} = await import('./audio.js');
    const add = Performance.prototype.add;
    Performance.prototype.add = function(reading, options) {
      const result = add.call(this, reading, options);
      window.scheduled = {sections: reading.trace.sections, seed: reading.seed, closed: this.closed,
                          notes: this.notes, bass: this.bass, length: this.length};
      return result;
    };
    window.seen = [];
    new MutationObserver(() => {
      const current = document.querySelector('#staff [data-sounding]');
      if (!current) return;
      const i = Number(current.dataset.sounding);
      if (window.seen.at(-1)?.i === i) return;
      window.seen.push({i, status: document.getElementById('status').value});
    }).observe(document.getElementById('staff'), {childList: true, subtree: true});
  });
  await page.click('#play');
  await page.waitForFunction(() => window.scheduled && window.seen.length &&
    document.querySelector('#play[data-on="true"]') && document.querySelector('#hand [data-key]'),
    {timeout: 180000});
  const take = await page.evaluate(() => window.scheduled);
  assert.equal(take.seed, seed);
  assert.equal(take.closed, true);
  assert.equal(take.bass.length, 98);
  assert.deepEqual(take.sections.map(s => [s.label, s.first, s.stop, s.phase, s.previous]),
    [['A', 0, 25, 5, 0], ['A', 25, 50, 5, 1], ['B', 50, 74, 5, 0], ['B', 74, 98, 5, 1]]);
  for (const s of take.sections) {
    const [pickup, downbeat] = s.label === 'A' ? [50, 43] : [53, 46];
    for (const [j, pitch] of [pickup, downbeat].entries()) {
      const [on, i, round] = take.bass[s.first + j];
      assert.deepEqual([i, round], [s.first + j, 1]);
      assert.ok(take.notes.some(([m, t]) => m === pitch && Math.abs(on - t) < 1e-6));
    }
  }
  console.log(take.notes.length, 'scheduled notes,', take.length.toFixed(2), 'seconds');
  for (const s of take.sections) {
    await page.waitForFunction(first => window.seen.some(x => x.i >= first), {timeout: 55000}, s.first);
    const line = await page.evaluate(first => window.seen.find(x => x.i >= first), s.first);
    assert.equal(line.i, s.first);
    assert.equal(line.status, 'Strain ' + s.label + (s.previous ? ' repeated' : '') + ' · A A B B');
    assert.equal(await page.$eval('#play .w', e => e.textContent.trim()), 'Pause');
    console.log(line.i, line.status);
  }
  await page.waitForFunction(() => window.seen.at(-1)?.i === 97 &&
    !document.querySelector('[data-sounding]') && document.querySelector('#stop').disabled,
    {timeout: 55000});
  assert.equal(await page.$eval('#play .w', e => e.textContent.trim()), 'Play');
  assert.deepEqual(errors, []);
  console.log('Reached the last bass and returned to Play');
} finally {
  await browser.close();
}
