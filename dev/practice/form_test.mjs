// Run against the same address, conversion, character, clock and take code as the preview.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';


const site = process.env.CONTINUONET_SITE || '../cbassuarez.github.io';
const lab = pathToFileURL(resolve(site, 'public/labs/continuonet') + '/');
const { instrument = 'harpsichord', seed = 71102, modules = {}, readings } =
  process.argv.some(s => s === '--context' || s === '--play') ? JSON.parse(readFileSync(0, 'utf8')) : {};
// Every mounted reader module must resolve to the same patched music parser.
// In particular, the address and the figure conversion must agree on beat zero.
const urls = new Map();
function moduleUrl(file) {
  if (urls.has(file)) return urls.get(file);
  let source=modules[file];
  if (!source && ['form.js','presets.js'].includes(file))
    source=readFileSync(new URL(file, import.meta.url),'utf8');
  if (!source) return new URL(file,lab).href;
  source=source.replace(/from '\.(?:\/)([^']+)'/g, (_,dep) => "from '" + moduleUrl(dep) + "'");
  const href='data:text/javascript;base64,'+Buffer.from(source).toString('base64');
  urls.set(file,href);
  return href;
}
const use = name => import(moduleUrl(name+'.js'));
const { PRESETS } = await use('presets');
const { open, address } = await use('address');
const { write, forPlayer } = await use('music');
const { characterOf, REGIONS } = await use('character');
const { Performance, Keyboard } = await use('audio');
const { pack, unpack, last, heard } = await use('take');
const { formOf, atStrain } = await use('form');
const cases = {};
let tested = 0;
for (const p of Object.values(PRESETS).flat()) {
  const params = new URLSearchParams({ k: p.k, m: p.m, n: p.n ?? 0, s: seed, b: p.b, g: p.g, i: instrument });
  for (const k of ['r', 'f', 'q']) if (p[k]) params.set(k, p[k]);
  const of = open(params);
  assert.equal(open(address(of)).instrument, instrument);
  const form = formOf(of);
  if (!p.form) {
    assert.equal(form, undefined);
    continue;
  }
  assert.ok(form, p.name + ' must match the rendered bass ' + write(of).text);
  assert.deepEqual(formOf(open(address(of))), form);
  assert.equal(formOf({ ...of, notes: of.notes.slice(1) }), undefined);
  assert.equal(form.counts.reduce((s, n) => s + n, 0), of.notes.length);
  assert.equal(new Set(form.order.map((_, i) =>
    atStrain(p, form.counts.slice(0, i).reduce((s, n) => s + n, 0)))).size, form.order.length);
  const { bpm, region, florid, timing, closing, genre } = characterOf(of);
  const [num, den] = of.meter.split('/').map(Number);
  const { text, silent, hands, light } = forPlayer(of);
  cases[p.name] = { text, silent, hands, light, form, key: of.key, meter: den === 4 && num < 5 ? num : of.meter,
    passes: 1, tries: 4, seed: of.seed, instrument: of.instrument, bpm, timing, closing,
    style: genre, school: REGIONS[region].school, florid };
  if (!readings?.[p.name]) continue;
  // Exercise real Performance.add and the exact take encoder without a WebAudio device.
  const playing = { notes: [], bass: [], rounds: [], tick() {} };
  Performance.prototype.add.call(playing, readings[p.name], { count: of.notes.length, rounds: 1, last: true });
  assert.ok(playing.closed);
  assert.deepEqual(playing.bass.map(row => row[1]), of.notes.map((_, i) => i));
  assert.deepEqual(playing.rounds, [0]);
  const saved = last(heard(playing, false), 1);
  const encoded = pack(saved);
  const detailed = instrument === 'viol';
  const version = detailed ? (saved.notes.some(n => n[3] > 255) ? 3 : 2) : 1;
  assert.equal(Buffer.from(encoded, 'base64url')[0], version);
  if (detailed) {
    assert.equal(unpack(encoded, { ...of, instrument: 'organ' }), null);
    assert.ok(saved.notes.every(n => n[3] > 1 && n[3] <= 511));
  }
  const replay = unpack(encoded, open(address(of)));
  assert.ok(replay, p.name);
  const issued = [...saved.notes].sort((a,b) => a[1] - b[1] || a[0] - b[0]);
  assert.deepEqual(replay.notes, issued.map(([m, on, off, tag]) =>
    [m, Math.round(on * 200) / 200, Math.round(off * 200) / 200, tag]));
  assert.equal(replay.bass.length, of.notes.length);
  assert.ok(replay.bass.every((t, i) => Math.abs(t - playing.bass[i][0]) <= .00251));
  if (instrument === 'organ') {
    const { keys: map } = JSON.parse(readFileSync(new URL('instrument.json', lab), 'utf8'));
    for (const note of replay.notes) {
      const [m, on, off, rank] = note;
      const calls = [];
      Keyboard.prototype.note.call({ map, organ: true, pipe: (...args) => calls.push(args) }, ...note, 'bus');
      const expected = [map[m].organ8, ...(rank ? [map[m].organ4] : [])];
      assert.deepEqual(calls, expected.map(row => [row, on, off, 'bus']));
    }
  }
  tested++;
}
if (!readings) process.stdout.write(JSON.stringify(cases));
else {
  assert.equal(tested, Object.keys(readings).length);
  console.log(tested, 'forms scheduled and reloaded as takes');
}
