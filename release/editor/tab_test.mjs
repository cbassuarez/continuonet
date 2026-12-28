// node tab_test.mjs <patched lab directory> (Node 22+). No audio device or browser required.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const lab = pathToFileURL(resolve(process.argv[2]) + '/');
const { parse } = await import(new URL('music.js', lab));
const { strike, inWriting, pack, unpack, heard, last } = await import(new URL('take.js', lab));
const { Performance } = await import(new URL('audio.js', lab));
const piece = { key: 'C', meter: '4/4', passes: 2, notes: parse('C3*1 D3*1 E3*1 F3*1', 'C') };
function score(order) {
  const bass = order.map((i, t) => [t, i, 1 + Math.floor(t / 4)]);
  // One bass plus two upper attacks per position. The last key crosses the boundary.
  const notes = order.flatMap((i, t) => [
    [[48, 50, 52, 53][i], t, t + .9, 0],
    [60 + t, t + .125, t + .5, 0],
    [72 + t, t + .625, t + 1.125, 0],
  ]);
  return { bass, notes, length: order.length + .25 };
}
function frames(score, times) {
  const written = [], from = { bass: -1, note: 0 };
  for (const now of times) strike(written, from, { ...score, now }, piece);
  assert.equal(strike(written, from, { ...score, now: times.at(-1) }, piece), false);
  return written;
}
const keys = w => w.map(col => col.map(mark => mark.m));
const score8 = score([0,1,2,3,0,1,2,3]);
const reading = { ...score8, bass: score8.bass.map(([t]) => t), rounds: 2 };
const saved = pack(reading);
const live = frames(score8, [0, 3.875]);
assert.deepEqual(keys(live), [[60,72], [61,73], [62,74], [63,75]]);
assert.deepEqual(live[1][0].on, [1, .125]);
assert.deepEqual(live[1][1].off, [2, .125]);
assert.deepEqual(live[3][1].off, [3, 1]);  // never draw backwards across a repeat
const repeat = frames(score8, [.2, 4.25]);
assert.deepEqual(keys(repeat), [[64], [61,73], [62,74], [63,75]]);
assert.ok(!repeat[0][0].past && repeat.slice(1).flat().every(mark => mark.past));
const finished = frames(score8, [score8.length]);
assert.deepEqual(keys(finished), [[64,76], [65,77], [66,78], [67,79]]);
assert.deepEqual(finished, inWriting(unpack(saved, piece), piece));
assert.equal(pack(unpack(saved, piece)), saved);

// Enter the next column for a lightly anticipated chord. Do not sweep in earlier notes.
const early = score([0,1]);
early.notes.push([84, .974, 1.1, 0], [85, .988, 1.2, 0]);
early.notes.sort((a,b) => a[1] - b[1]);
assert.deepEqual(keys(frames(early, [1.25])), [[60,72,84], [85,61]]);
const jump = score([0,1,2,1,2,3,3]);
const middle = frames(jump, [3.5]);
assert.deepEqual(keys(middle), [[60,72], [63], [62,74]]);
assert.ok(!middle[0][0].past && !middle[1][0].past && middle[2].every(mark => mark.past));
assert.deepEqual(middle[2][1].off, [2, 1]);
assert.deepEqual(keys(frames(jump, [6.5])), [[60,72],[63,75],[64,76],[66]]);
let comparisons = 0;
for (const s of [score8, early, jump]) {
  const paced = [], cursor = { bass: -1, note: 0 };
  for (let i = 0; i <= s.length * 120; i++) {
    const now = i / 120;
    strike(paced, cursor, { ...s, now }, piece);
    assert.deepEqual(frames(s, [now]), paced);
    comparisons++;
  }
}

// Exercise the actual record() lifecycle without a DOM. Drop all animation frames until
// natural completion, and in one run also suspend the scheduling timer past its horizon.
const record = readFileSync(new URL('script.js', lab), 'utf8').match(/function record\(\) \{[\s\S]*?\n\}/)[0];
const wire = new Function('performance', 'piece', 'strike', 'requestAnimationFrame', 'cancelAnimationFrame', '$', `
  let written, follow;
  function struck(from) { strike(written, from, performance, piece); }
  ${record}
  record();
  return { marks: () => written, end() { performance = null; } };
`);
for (const suspended of [false, true]) {
  const calls = [], shown = [];
  let page, pending, ended = 0;
  const context = { currentTime: 0, createGain: () => ({ gain: { setTargetAtTime() {} }, connect() {}, disconnect() {} }) };
  const run = new Performance({ context, note: (m, on, off) => {
    assert.ok(on >= context.currentTime, 'never submit an expired attack');
    calls.push([m, on, off]);
  } }, { onBass: (i,n) => shown.push([i,n]), onEnd: () => { ended++; page.end(); } });
  clearInterval(run.timer);
  run.add(reading, { count: 4, rounds: 2, last: true });
  page = wire(run, piece, strike, step => { pending = step; return 1; }, () => {}, () => ({}));
  const wake = t => { context.currentTime = run.start + t; run.tick(); };
  wake(.25);
  pending();
  assert.deepEqual(keys(page.marks()), [[60]]);
  if (!suspended) for (const t of [1.25,2.25,3.25]) wake(t);
  wake(4.25);
  assert.deepEqual(shown.at(-1), [0,2]);
  if (suspended) assert.deepEqual(shown, [[0,1], [0,2]]);
  pending();
  assert.deepEqual(page.marks(), repeat);
  for (const t of [5.25,6.25,7.25,10]) wake(t);
  assert.equal(ended, 1);
  assert.deepEqual(page.marks(), finished);
  pending();
  assert.deepEqual(page.marks(), finished);
  const expected = reading.notes.filter(([,on]) => !suspended || on < 2.75 || on >= 4.25);
  assert.deepEqual(calls, expected.map(([m,on,off]) => [m,run.start + on,run.start + off]));
  assert.equal(pack(last(heard(run), 2)), saved);
}
console.log('Passed', comparisons, 'frame comparisons, repeat ownership, natural finish, audio deadlines and saved-take identity.');
