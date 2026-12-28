// Replay only committed segments against the lab's actual scheduling and
// mapping code. No audio output, no gesture sampling and no browser history.
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';

const {audio, mapping, checks} = JSON.parse(readFileSync(0,'utf8'));
const load = code => import('data:text/javascript;base64,' + Buffer.from(code).toString('base64'));
const {Performance} = await load(audio);
const {targets} = await load(mapping);

function same(actual,expected) {
  if (typeof expected === 'number') {
    assert.ok(Math.abs(actual-expected) < 1e-7);
  } else if (Array.isArray(expected)) {
    assert.equal(actual.length,expected.length);
    expected.forEach((x,i) => same(actual[i],x));
  } else if (expected && typeof expected === 'object') {
    assert.deepEqual(Object.keys(actual).sort(),Object.keys(expected).sort());
    for (const k of Object.keys(expected)) same(actual[k],expected[k]);
  } else assert.equal(actual,expected);
}
const results = checks.map(({run,readings}) => {
  const perf = {notes:[],bass:[],rounds:[],stops:[],length:0,now:-1,tick(){}};
  assert.equal(run.segments.length,readings.length);
  for (const [i,reading] of readings.entries()) {
    const step = run.segments[i];
    assert.equal(step.count,run.count);
    same(perf.length,step.start);
    // Same pause applied by dev/sequence.py before Performance.add.
    const d = (reading.join29?.pause_ms ?? 0) / 1000;
    if (d) {
      reading.length += d;
      reading.bass = reading.bass.map(t => t+d);
      reading.notes = reading.notes.map(([m,a,b,k]) => [m,a+d,b+d,k]);
    }
    Performance.prototype.add.call(perf,reading,step);
    perf.stops[perf.bass.length-1] = perf.length;
    same(perf.length,step.end);
  }
  for (const field of ['notes','bass','rounds','length','closed']) same(perf[field],run[field]);
  const map = targets({...perf,piece:run.piece,count:run.count,upbeat:run.upbeat,finished:perf.closed});
  // Lasso selections are user input. Replay validates the indices against
  // exact scheduled notes, independently of the unchanged structural map.
  same(map,run.targets.filter(t => t.kind !== 'lasso'));
  for (const t of run.targets.filter(t => t.kind === 'lasso')) {
    const ids = t.noteIndices;
    assert.ok(Array.isArray(ids) && ids.length);
    let start = Infinity, end = -Infinity;
    for (const [i,idx] of ids.entries()) {
      assert.ok(Number.isSafeInteger(idx) && idx >= 0 && idx < perf.notes.length && (!i || ids[i-1] < idx));
      same(perf.notes[idx], run.notes[idx]);
      start = Math.min(start, perf.notes[idx][1]);
      end = Math.max(end, perf.notes[idx][2]);
    }
    same(start, t.start);
    same(end, t.end);
  }
  return {notes:perf.notes.length,targets:run.targets.length,segments:readings.length};
});
process.stdout.write(JSON.stringify(results));
