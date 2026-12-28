// node dev/practice/catalog_test.mjs [--scores] from the ContinuoNet checkout.
import assert from 'node:assert/strict';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { PRESETS } from './presets.js';

const site = process.env.CONTINUONET_SITE || '../cbassuarez.github.io';
const lab = pathToFileURL(resolve(site, 'public/labs/continuonet') + '/');
const load = path => import(new URL(path, lab));
const { open, address } = await load('address.js');
const { barLength, parse, write, forPlayer, midiOf, signature } = await load('music.js');
const { characterOf, REGIONS } = await load('character.js');

const rows = Object.values(PRESETS).flat();
const original = (await load('presets.js')).PRESETS;
assert.equal(new Set(rows.map(p => p.name)).size, rows.length);
for (const old of Object.values(original).flat()) {
  const row = rows.find(p => p.name === old.name);
  assert.ok(row, 'Missing ' + old.name);
  if (original.Dances.includes(old)) continue;
  for (const key of ['k', 'm', 'n', 'b', 'f', 'g', 'r', 'q'])
    assert.equal(row[key], old[key], old.name + ' ' + key);
}
const additions = PRESETS['Airs and sonatas'];
for (const composer of ['Francesca Caccini', 'Isabella Leonarda', 'Barbara Strozzi'])
  assert.ok(additions.some(p => p.name.startsWith(composer + ', ') && p.by.includes(p.name)), composer);

const seen = new Set();
const scores = {};
for (const p of rows) {
  assert.equal(new URL(p.sourceUrl).protocol, 'https:', p.name);
  assert.ok(p.sourceLabel.trim() && p.by.trim(), p.name);
  assert.equal(Boolean(p.comparison), p.sourceLabel.includes('Compare '), p.name);
  const params = new URLSearchParams({ k: p.k, m: p.m, n: p.n ?? 0, s: 71102, b: p.b, g: p.g });
  for (const key of ['r', 'q', 'f']) if (p[key]) params.set(key, p[key]);
  const piece = open(params);
  const { text, finish } = write(open(address(piece)));
  assert.equal(text, p.b, p.name);
  assert.equal(finish || '', p.f || '', p.name);
  const identity = JSON.stringify([p.k, p.m, text, finish]);
  assert.ok(!seen.has(identity), p.name);
  seen.add(identity);
  const music = forPlayer(piece);
  assert.ok(!music.text.includes('?'), p.name);
  if (p.form || additions.includes(p)) {
    for (const bar of p.b.split('|'))
      assert.equal(parse(bar, p.k).reduce((s, n) => s + n.dur, 0), barLength(p.m), p.name + ' ' + bar);
  }
  if (PRESETS.Dances.includes(p)) {
    const { kind, order, sections } = p.form;
    assert.equal(p.n, 1);
    assert.equal(p.f, undefined);
    assert.equal(order.join(''), { binary: 'AABB', rondeau: 'ABACA' }[kind]);
    assert.equal(new Set(Object.values(sections)).size, Object.keys(sections).length);
    assert.equal(order.map(label => sections[label]).join(' | '), p.b);
    const root = parse(p.k.replace('m', '') + '3*1', p.k)[0];
    const pitchClass = n => midiOf(n, signature(p.k)) % 12;
    assert.equal(pitchClass(piece.notes.at(-1)), pitchClass(root), p.name);
    for (const section of Object.values(sections)) {
      const notes = parse(section, p.k);
      assert.ok(notes.length >= 3 && !notes[0].rest, p.name);
    }
  } else if (additions.includes(p)) {
    const { bpm, region, florid, timing, closing, genre } = characterOf(piece);
    scores[p.name] = { ...music, key: piece.key, meter: piece.meter === '4/4' ? 4 : piece.meter,
      passes: 1, tries: 4, seed: piece.seed, bpm, timing, closing, style: genre,
      school: REGIONS[region].school, florid };
  }
}
assert.ok(PRESETS.Dances.some(p => p.form.kind === 'rondeau'));
assert.ok(PRESETS.Dances.some(p => p.form.kind === 'binary'));

// The pickup belongs to the end of the outgoing strain. The final tonic of
// the whole dance must still be available as an uninterrupted close.
const dance = name => PRESETS.Dances.find(row => row.name === name);
function section(name, label) {
  const p = dance(name);
  const notes = parse(p.form.sections[label], p.k);
  return notes.map(n => [midiOf(n, signature(p.k)), n.dur, n.fig]);
}
for (const [name, meter, region, pickup] of [
  ['Bourrée', '2/2', 'french', [[60, 1]]],
  ['Passepied', '3/8', 'french', [[62, 0.5]]],
  ['Gavotta', '2/2', 'italian', [[57, 1], [52, 1]]],
]) {
  const p = dance(name);
  assert.deepEqual([p.m, p.r], [meter, region], name);
  const source = original.Dances.find(row => row.name === name).b;
  const adapted = name === 'Gavotta' ? source.replace('r*2', 'E2:#*2') : source;
  assert.equal(p.form.sections.A, adapted, name);
  const a = section(name, 'A');
  assert.deepEqual(a.slice(-pickup.length).map(n => n.slice(0, 2)), pickup, name);
  assert.ok(a.at(-pickup.length - 1)[1] > a.at(-1)[1], name);
  assert.equal(section(name, 'B').at(-1)[1], barLength(meter), name);
}
assert.deepEqual([dance('Rondeau').m, dance('Rondeau').g], ['2/2', 'gavotte']);
const rondeau = ['A', 'B', 'C'].map(label => section('Rondeau', label));
assert.deepEqual(rondeau.map(s => s.reduce((t, n) => t + n[1], 0) / 4), [4, 4, 8]);
assert.equal(new Set(rondeau.map(s => s.map(n => n[1]).join(','))).size, 3);
for (const [s, goal] of [[rondeau[1], 41], [rondeau[2], 45]]) {
  assert.deepEqual(s.slice(-3).map(n => n.slice(0, 2)), [[goal, 2], [43, 1], [45, 1]]);
  assert.equal(s.at(-1)[2], '#');
}
assert.ok(rondeau[2].some(n => n[2] === '7-6'));
assert.equal(rondeau[0].at(-1)[1], 4);

// Three sixteenth units, one, then two. Each gesture fills one dotted
// quarter in 12/8 and alternates with simpler pulses.
assert.deepEqual([dance('Siciliana').m, dance('Siciliana').g], ['12/8', 'sicilienne']);
const cells = section('Siciliana', 'B').map(n => n[1]);
const offsets = [];
let pulse = 0;
for (const [i, d] of cells.entries()) {
  if (d === 0.75) {
    assert.deepEqual(cells.slice(i, i + 3), [0.75, 0.25, 0.5]);
    offsets.push(pulse);
  }
  pulse += d;
}
assert.deepEqual(offsets, [0, 9]);
assert.ok(section('Siciliana', 'B').some(n => n[2] === '4-#'));
if (process.argv.includes('--scores')) process.stdout.write(JSON.stringify(scores));
else console.log(rows.length, 'distinct sourced presets,', PRESETS.Dances.length,
  'complete dance plans,', additions.length, 'new airs and sonatas');
