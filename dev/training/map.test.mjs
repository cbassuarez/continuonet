import assert from 'node:assert/strict';
import test from 'node:test';
import { geometry, targets } from './map.mjs';

const score = (...ds) => ({ meter: '4/4', passes: 1, notes: ds.map(dur => ({ dur })) });
const of = (items, kind) => items.filter(t => t.kind === kind);
const measureTimes = items => of(items, 'measure').map(t => [t.round, t.measure, t.start, t.end]);
const span = (line, x, right, from, d) => ({ line, x, right, from, d });
const layout = (columns, lines) => ({ columns: columns.map(parts => ({ parts })), lines, width: 800, pitch: 260 });

test('committed bass clock, rests, meter pulse and independent final judgment', () => {
  const piece = { ...score(1, 2, 3), meter: '6/8' };
  piece.notes[1].rest = true;
  const all = targets({ piece, bass: [[0, 0, 1], [1, 1, 1], [5, 2, 1]], rounds: [0], length: 8, closed: true });
  assert.deepEqual(measureTimes(all), [[1, 1, 0, 5], [1, 2, 5, 8]]);
  const [, boundary, bar, end] = all;
  assert.deepEqual([boundary.start, boundary.at, boundary.end], [2, 5, 6.5]);
  assert.deepEqual(boundary.indices, [1, 2]);
  assert.equal(end.kind, 'ending');
  assert.notEqual(end.id, bar.id);
  assert.deepEqual([end.start, end.end], [5, 8]);
});

test('pickup, complementary last measure and written-out returns keep their own addresses', () => {
  const piece = score(1, 4, 3, 1, 4, 3);
  for (const i of [0, 1, 3, 4]) piece.notes[i].barAfter = true;
  const run = { piece, bass: [0, 1, 5, 8, 9, 13], rounds: 1, length: 16, closed: true };
  const all = targets(run);
  assert.deepEqual(measureTimes(all), [[1, 1, 0, 1], [1, 2, 1, 5], [1, 3, 5, 9], [1, 4, 9, 13], [1, 5, 13, 16]]);
  assert.deepEqual(of(all, 'measure')[2].indices, [2, 3]);
  assert.deepEqual(targets({ ...run, upbeat: 3 }), all);
  piece.notes[2].barAfter = true;
  assert.equal(targets(run)[0].end, 4, 'stale pickup marker after an edit');
});

test('stream extensions retain previous marks and distinguish outgoing repeat from final', () => {
  const piece = { ...score(4, 4, 4), passes: 0, finish: true };
  const first = { piece, bass: [[0, 0, 1], [4, 1, 1]], rounds: [0], length: 8, closed: false };
  const a = targets(first);
  assert.equal(a.length, 3);
  assert.deepEqual(targets({ ...first, closed: true, finished: false }), a);
  const b = targets({ ...first, bass: [...first.bass, [8.05, 0, 2], [12, 1, 2], [16, 2, 2]],
    stops: [4, 8], rounds: [0, 8.05], length: 20, closed: true });
  assert.deepEqual(b.slice(0, a.length), a);
  assert.deepEqual([b[3].start, b[3].at, b[3].round, b[3].nextRound], [7, 8.05, 1, 2]);
  assert.deepEqual(b[3].indices, [1, 0]);
  assert.equal(new Set(b.map(t => t.id)).size, b.length);
  assert.deepEqual(measureTimes(b).slice(-3), [[2, 1, 8.05, 12], [2, 2, 12, 16], [2, 3, 16, 20]]);
  assert.deepEqual([b.at(-1).round, b.at(-1).indices], [2, [2]]);
  const image = layout([[span(0, 70, 150, 0, 4)], [span(0, 165, 240, 0, 4)], [span(0, 265, 340, 0, 4)]],
    [{ barlines: [150, 242.6], end: 345.2 }]);
  const previous = geometry(image, b, 1), final = geometry(image, b, 2);
  assert.equal(previous.at(-1).id, b[3].id);
  assert.equal(previous.at(-1).x + previous.at(-1).width / 2, 242.6);
  assert.equal(final.at(-1).id, b.at(-1).id);
  assert.equal(final.at(-1).x + final.at(-1).width / 2, 345.2);
});

test('a replay does not require new model output or invent a note for an implicit close', () => {
  const piece = score(4);
  const a = targets({ piece, bass: [0, 4], rounds: 1, length: 5, closed: true });
  assert.deepEqual(measureTimes(a), [[1, 1, 0, 4]]);
  assert.deepEqual([a.at(-1).indices, a.at(-1).end], [[0], 5]);
});

test('one note can cross a barline, one bar can wrap without a transition', () => {
  const all = targets({ piece: score(2, 6), bass: [0, 1], rounds: 1, length: 10, closed: true });
  assert.deepEqual(measureTimes(all), [[1, 1, 0, 4], [1, 2, 4, 10]]);
  assert.deepEqual(all[1].indices, [1, 1]);
  const image = layout([[span(0, 80, 200, 0, 2)], [span(1, 80, 180, 0, 2), span(1, 195, 320, 2, 4)]],
    [{ barlines: [], end: null }, { barlines: [180], end: 325 }]);
  const boxes = geometry(image, all, 1);
  assert.deepEqual(boxes.map(b => [b.id, b.line]), [
    [all[0].id, 0], [all[0].id, 1], [all[2].id, 1], [all[1].id, 1], [all[3].id, 1],
  ]);
  assert.equal(boxes[1].y, image.pitch);
  assert.deepEqual(geometry(image, all, 2), []);
});

test('a single historical long sign admits a target for each sounding bar', () => {
  const all = targets({ piece: score(8), bass: [0], length: 8, closed: true });
  const image = layout([[span(0, 90, 270, 0, 8)]], [{ barlines: [], end: 275 }]);
  assert.deepEqual(geometry(image, all, 1).slice(0, 2).map(m => [m.x, m.width]), [[90, 90], [180, 90]]);
});

test('refuse mismatched or partial schedules instead of shifting marks to another pass', () => {
  const base = { piece: score(2, 2), bass: [[0, 0, 1], [1, 1, 1]], rounds: [0], length: 2, closed: true };
  for (const bad of [{ rounds: [0, 1] }, { bass: [[0, 1, 1], [1, 0, 1]] }, { bass: [1, 1] },
    { length: 0 }, { bass: [] }, { piece: score(0) }, { piece: score() }]) {
    assert.deepEqual(targets({ ...base, ...bad }), []);
  }
});

test('a narrow intermediate viewport never paints an invisible transition or negative rectangle', () => {
  const all = targets({ piece: score(4,4), bass: [0, 2], length: 4, closed: true });
  const image = layout([[span(0, 80, 300, 0, 4)], [span(0, 300, 500, 0, 4)]],
    [{ barlines: [300], end: 500 }]);
  image.width = 140;
  assert.deepEqual(geometry(image, all, 1).map(b => [b.id, b.width]), [['r1-m1', 60]]);
  image.width = 600;
  assert.equal(geometry(image, all, 1).length, 4);
});

test('clicks follow the ink in each half of a partly redrawn measure', () => {
  const piece = { ...score(2, 2, 4), passes: 2 };
  const all = targets({ piece, bass: [0, 2, 4, 8, 11, 14], rounds: 2, length: 20, closed: true });
  const image = layout([[span(0, 60, 150, 0, 2)], [span(0, 150, 240, 0, 2)], [span(0, 255, 380, 0, 4)]],
    [{ barlines: [240], end: 385 }]);
  const boxes = geometry(image, all, 2, [2, 1, 1]);
  assert.deepEqual(boxes.map(b => b.id), ['r2-m1', 'r1-m1', 'r1-m2', 'r1-m1-r1-m2', 'r1-m2-r2-m1']);
  assert.deepEqual(boxes.slice(0, 2).map(b => [b.x, b.width, b.round, b.start, b.end]),
    [[60, 90, 2, 8, 14], [150, 90, 1, 0, 4]]);
  assert.equal(boxes.at(-1).at, 8);
  assert.equal(boxes.at(-1).nextRound, 2);
  assert.deepEqual(of(boxes, 'ending'), []);
  // The outgoing barline follows the departure even while its arrival is older.
  const later = geometry(image, all, 2, [2, 2, 1]);
  assert.deepEqual(of(later, 'transition').map(b => b.id), ['r2-m1-r2-m2', 'r1-m2-r2-m1']);
  assert.deepEqual(geometry(image, all, 2, [2, 2, 2]), geometry(image, all, 2));
  assert.deepEqual(geometry(image, all, 2, [, , 1]), later);
});

test('the previous outgoing repeat survives in an open stream and suppresses a pending coda', () => {
  const piece = { ...score(4, 4, 4), passes: 0, finish: true };
  const image = layout([[span(0, 60, 180, 0, 4)], [span(1, 45, 220, 0, 4)], [span(1, 245, 360, 0, 4)]],
    [{ barlines: [180], end: null }, { barlines: [222.6], end: 365 }]);
  const run = { piece, bass: [0, 4, 8, 12, 16, 20], rounds: 3, length: 24, closed: false };
  const open = targets(run);
  const closed = targets({ ...run, bass: [...run.bass, 24], length: 28, closed: true });
  const old = geometry(image, open, 3, [3, 2]);
  assert.deepEqual(old.map(b => b.id), ['r3-m1', 'r2-m2', 'r3-m1-r3-m2', 'r2-m2-r3-m1']);
  assert.deepEqual(geometry(image, closed, 3, [3, 2]), old);
  assert.equal(geometry(image, closed, 3, [3, 3, 3]).at(-1).id, 'r3-ending');
  assert.deepEqual(geometry(image, closed, 3, [2, 2]), geometry(image, closed, 2));
});
