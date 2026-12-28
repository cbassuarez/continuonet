// Run node dev/practice/unisson_balance_test.mjs. No audio context or recordings required.
import assert from 'node:assert/strict';
import {existsSync, readFileSync} from 'node:fs';
import test from 'node:test';
import {Strings, sample} from './strings.js';

const read = path => readFileSync(new URL(path, import.meta.url), 'utf8');
const {pairs} = JSON.parse(read('../../pretrain/instrument_practice/unisson_levels.json'));
const manifest = '../../local/instrument_practice/banks/viol/manifest.json';
const notes = existsSync(new URL(manifest, import.meta.url)) && JSON.parse(read(manifest)).notes;
// Load the helper alongside the real private gesture decoder, as in the preview.
const source = [read('strings.js'), 'const unissonLevels = ' + JSON.stringify(pairs) + ';',
  read('unisson_balance.js'), 'export {unissonBalance};'].join('\n');
const {unissonBalance} = await import('data:text/javascript;base64,' + Buffer.from(source).toString('base64'));

const at = 1.375;
const table = Object.entries(pairs).map(([id, pair]) => {
  const [key, layer] = id.split('/').map(Number);
  const upper = [0,62,57,52,48,43].indexOf(key);
  assert.ok(upper > 0);
  assert.notEqual(pair.hashes[0], pair.hashes[1]);
  function attack(open) {
    const course = upper + Number(!open);
    const tag = course * 2 + layer * 16 + Number(open) * 128;
    const sha256 = pair.hashes[Number(open)];
    const row = notes ? sample(notes[key], {course,layer,open}) : {course,sha256};
    assert.equal(row.course, course);
    assert.equal(row.sha256, sha256);
    return {key, tag, on: at, row, gain: open ? pair.opened : pair.stopped};
  }
  return {id, key, layer, attacks: [attack(false), attack(true)]};
});
assert.ok(table.some(x => x.id === '62/1'));

function issue(strings, bus, {key, tag, on, row}) {
  const calls = [];
  const contact = {gain: {setValueAtTime(...args) { calls.push(args); }}};
  unissonBalance.call(strings, bus, contact, key, tag, on, row);
  return calls;
}

for (const {id,key,layer,attacks} of table) {
  test(id + ' balances each course once, in either order and bow direction', () => {
    for (const direction of [0,1]) for (const first of [0,1]) {
      const instrument = new Strings({}, 'viol'), bus = {};
      const [a,b] = [attacks[first],attacks[1-first]].map(x => ({...x,tag:x.tag|direction}));
      const left = issue(instrument,bus,a);
      assert.deepEqual(left, []);
      const right = issue(instrument,bus,b);
      // Same pitch and timestamp once more must not reuse either member.
      const third = issue(instrument,bus,a);
      assert.deepEqual(third, []);
      assert.deepEqual(left, [[a.gain,at]]);
      assert.deepEqual(right, [[b.gain,at]]);
      // An independent later attack cannot pick up this third contact.
      assert.deepEqual(issue(instrument,bus,{...b,on:at+.1}), []);
      assert.deepEqual(third, []);
    }
  });

  test(id + ' declines near matches on either side', () => {
    for (const first of [0,1]) {
      const a = attacks[first], b = attacks[1-first];
      const other = table.find(x => x.key !== key && x.layer === layer);
      const alternate = table.find(x => x.key === key && x.layer !== layer);
      const invalid = {
        timestamp: {...b,on:at+1/48000},
        direction: {...b,tag:b.tag^1},
        midi: {...b,key:key+1},
        layer: {...b,tag:(b.tag&~48)|48},
        legato: {...b,tag:b.tag|64},
        tasto: {...b,tag:b.tag|256},
        legacy: {...b,tag:1},
        role: {...b,tag:b.tag^128},
        hash: {...b,row:{...b.row,sha256:'unverified'}},
        missingHash: {...b,row:{course:b.row.course}},
        wrongCourse: {...b,row:{...b.row,course:a.row.course}},
        sameCourse: a
      };
      if (other) invalid.otherVerifiedPitch = other.attacks[1-first];
      if (alternate) invalid.otherVerifiedLayer = alternate.attacks[1-first];
      for (const [reason,bad] of Object.entries(invalid)) {
        for (const order of [[a,bad],[bad,a]]) {
          const instrument = new Strings({}, 'viol'), bus = {};
          const calls = order.map(x => issue(instrument,bus,x));
          assert.deepEqual(calls,[[],[]],reason);
        }
      }
      // An intervening ineligible contact must invalidate a pending pair.
      const instrument = new Strings({}, 'viol'), bus = {};
      const calls = [a,invalid.hash,b].map(x => issue(instrument,bus,x));
      assert.deepEqual(calls,[[],[],[]]);
    }
  });

  test(id + ' isolates buses and Strings instances', () => {
    for (const separate of ['bus','instance']) {
      const player = new Strings({}, 'viol'), bus = {};
      const player2 = separate === 'instance' ? new Strings({}, 'viol') : player;
      const bus2 = separate === 'bus' ? {} : bus;
      const [low,high] = attacks;
      const a = issue(player,bus,low), b = issue(player2,bus2,high);
      assert.deepEqual([a,b],[[],[]]);
      const c = issue(player,bus,high);
      assert.deepEqual([a,b,c],[[[low.gain,at]],[],[[high.gain,at]]]);
      const d = issue(player2,bus2,low);
      assert.deepEqual([b,d],[[[high.gain,at]],[[low.gain,at]]]);
    }
  });
}
