// Run against the staged, versioned lab, including its saved take protocol.
import assert from 'node:assert/strict';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const lab = pathToFileURL(resolve(process.argv[2]) + '/');
const load = key => import(new URL(key + '.js', lab));
const { open, address } = await load('address');
const { compact, expand, route, sections, encode, spliceNotes, passage, credited } = await load('repeats');
const { PRESETS } = await load('presets');
const { write, forPlayer } = await load('music');
const { formOf } = await load('form');
const { body, pack, unpack, inWriting, strike } = await load('take');
const { engrave, handStaff } = await load('staff');

let binaries = 0, layouts = 0;
for (const p of Object.values(PRESETS).flat()) {
  const c = compact(p);
  if (!c.ranges) {
    assert.equal(c, p);
    continue;
  }
  binaries++;
  const source = open(new URLSearchParams({ k: p.k, m: p.m, n: 1, b: p.b }));
  assert.equal(route(source), null);
  const one = open(new URLSearchParams({ k: p.k, m: p.m, n: 1, b: c.b, z: encode(c.ranges) }));
  assert.equal(write(one).text, c.b);
  assert.deepEqual(forPlayer(expand(one)), forPlayer(source));
  assert.deepEqual(formOf(expand(one)), formOf(source));
  assert.equal(body(one), body(source));
  const [a,b] = c.ranges;
  for (const ranges of [[], [a], [b], [a,b]]) {
    const piece = open(address({ ...one, sections: ranges }));
    const order = (ranges.includes(a) ? 'AA' : 'A') + (ranges.includes(b) ? 'BB' : 'B');
    const preset = credited(c, piece);
    assert.equal(preset.form.order.join(''), order);
    assert.equal(write(expand(piece)).text, [...order].map(k => p.form.sections[k]).join(p.form.pickup ? ' ' : ' | '));
    assert.equal(encode(sections(piece)), encode(ranges));
    assert.equal(passage(piece, preset, body(piece) - 1).includes('repeated'), ranges.includes(b));
    for (const old of [true,false]) for (const width of [320,810,1300]) {
      piece.old = old;
      const image = engrave(piece, { width, selected: 0, sounding: -1, unreadable: new Set(), ghost: null });
      const upper = handStaff(piece, image);
      const signs = ranges.flatMap(r => [['start',r.from],['end',r.to+1]]);
      for (const [prefix, svg] of [['', image.svg], ['hand', upper]]) {
        // The link worker removes single-word data attributes before parsing XML.
        assert.doesNotMatch(svg, / data-[a-z]+-/);
        assert.equal(svg.split('data-' + prefix + 'repeat=').length - 1, signs.length);
        for (const [kind, i] of signs)
          assert(svg.includes('data-' + prefix + 'repeat="' + kind + '" data-boundary="' + i + '"'));
      }
      layouts++;
    }
  }
}
assert.equal(binaries,16);

const notes = z => open(new URLSearchParams({k:'C',m:'4/4',n:2,b:'C3*1 D3*1 E3*1 F3*1', f:'G3*2', z}));
for (const z of ['0-2','2-1','1-2.2-3','2-4.1-1','2-5','1-2x','1-1.1-1']) assert.throws(() => notes(z));
const piece = notes('1-2.3-4');
assert.equal(body(piece),8);
assert.deepEqual(route(piece),[0,1,0,1,2,3,2,3,4]);
assert.equal(write(expand(piece)).finish,'G3*2');
const bass = Array.from({length:17},(_,i)=>i);
const reading = { notes:bass.map(i=>[60+i,i,i+.5,0]), bass, rounds:2, length:17 };
const saved = unpack(pack(reading),open(address(piece)));
assert.deepEqual(saved,reading);
const keys = w => w.map(col => col.map(mark=>mark.m));
const written=[], cursor={bass:-1,note:0};
const rows=bass.map(t=>[t,t<16?t%8:8]);
for (const now of [.01,6.2,7.2,9.8,17]) strike(written,cursor,{...reading,bass:rows,now},piece);
assert.deepEqual(keys(written),[[70],[71],[74],[75],[76]]);
assert.deepEqual(written,inWriting(saved,piece));
assert.equal(unpack(pack(reading),notes('1-2')),null);
const inserted = {...piece.notes[0]};
spliceNotes(piece,2,0,inserted);
assert.equal(encode(piece.sections),'1-2.4-5');
spliceNotes(piece,1,0,inserted);
assert.equal(encode(piece.sections),'1-3.5-6');
spliceNotes(piece,0,3);
assert.equal(encode(piece.sections),'2-3');
spliceNotes(piece,1,1);
assert.equal(encode(piece.sections),'2-2');
spliceNotes(piece,1,1);
assert.equal(address(piece).has('z'),false);
console.log('Passed',binaries,'binary dances,',layouts,'layouts, both hands, pickups, edits, saved and delayed replay.');
