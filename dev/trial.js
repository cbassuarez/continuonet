// This row belongs only to the local research player. It uses the site's audio clock.
import { signature, spell, LETTERS } from './music.js';

const el = id => document.getElementById('r22-' + id);
import {current, mode, travel, examples, passage} from './settings.js';
function identify() {
  const score = new URLSearchParams(location.hash.slice(1));
  // A preset selection replaces the score in the fragment, leaving the query intact.
  const id = current.get('example'), candidate = Object.hasOwn(examples, id) && examples[id];
  el('case').value = candidate && candidate[0] === score.get('k') &&
    candidate[1] === score.get('b') && (candidate[5] ?? '4/4') === score.get('m') ? id : '';
}
identify();
window.addEventListener('hashchange', identify);
el('mode').value = mode;
if (!el('mode').value) throw new Error('Unknown R022 interpretation');
el('join').value = current.get('join') || '5';
el('at').hidden = !travel.includes(mode);
el('case').onchange = e => { if (examples[e.target.value]) location.assign(passage(e.target.value)); };
function apply() {
  const path = new URL(location.href), hash = new URLSearchParams(location.hash.slice(1));
  hash.delete('p');
  path.hash = hash;
  path.searchParams.set('study', el('mode').value);
  path.searchParams.set('join', el('join').value);
  location.assign(path);
}
el('mode').onchange = apply;
el('join').onchange = () => { if (el('join').checkValidity() && el('join').value) apply(); };
const outcome = el('result');
const info = 'Subscripts show the player’s chosen fingers.';
outcome.textContent = info;
document.getElementById('preset').addEventListener('change', () => {
  queueMicrotask(() => {
    identify();
    outcome.textContent = info;
  });
});
function describe(trace) {
  if (!trace) return 'Saved notes · hand data unavailable';
  const {details:d} = trace;
  if (d.reason) return d.reason;
  if (d.actual) {
    const a = d.actual;
    return [d.selected, a.distance + ' semitones', Math.round(a.gap_ms) + ' ms gap'].join(' · ');
  }
  if (d.status) return d.applied ? 'Explicit gesture · bass ' + (d.changes[0].slot+1) : 'No eligible gesture';
  const role = d.approaches?.[0];
  const changed = trace.changed ? 'changed' : 'original';
  return role ? [role.primary, role.degree, changed].join(' · ') : 'Original playing';
}
const playing = new WeakMap();
export function observe(performance, reading, {count, rounds, last: closing}) {
  const summary = describe(reading.trace);
  const state = playing.get(performance) ?? {rows: [], run: null};
  // An open stretch includes unused lookahead. Last round can also replace queued bars.
  const length = closing ? reading.bass.length : count * rounds;
  state.rows.length = performance.bass.length - length;
  for (let i=0; i<length; ++i) {
    const beat = reading.trace?.meter?.[i];
    const ending = !closing && beat?.ending === 'stop' ? 'turnaround' : beat?.ending;
    const caption = beat ? [beat.meter, beat.strength, beat.phase, ending]
      .filter(x => x && x !== 'inside').join(' · ') : summary;
    state.rows.push({caption, summary, fingers:Boolean(reading.contacts)});
  }
  if (playing.has(performance)) return;
  playing.set(performance, state);
  outcome.textContent = summary;
  const sig = signature(reading.input?.key ?? 'C');
  const labels = new Map();
  function label(m) {
    if (!labels.has(m)) {
      const {step, alter} = spell(m, [], sig);
      labels.set(m, LETTERS[step%7] + (alter === -1 ? '♭' : alter === 1 ? '♯' : '') + Math.floor(step/7));
    }
    return labels.get(m);
  }
  const last = {L:null,R:null};
  const frame = () => {
    const t = performance.now;
    const row = state.rows[performance.shown];
    if (row && outcome.textContent !== row.caption) outcome.textContent = row.caption;
    const live = {L:[], R:[]};
    for (const note of performance.notes) {
      const [m,on,off] = note, a = note.contact;
      if (on > t) break;
      if (!a || off <= t) continue;
      const change = a.transfer;
      const finger = change && t >= note.offset + change.end ? change.fingers[1] : a.finger;
      live[a.hand].push([m,finger]);
    }
    for (const h of ['L','R']) {
      const keys = live[h].sort((a,b)=>a[0]-b[0]);
      const id = JSON.stringify(keys);
      if (id === last[h]) continue;
      last[h] = id;
      const out = el(h === 'L' ? 'lh' : 'rh');
      out.replaceChildren();
      if (!row?.fingers && !keys.length) continue;
      out.append(h === 'L' ? 'Left ' : 'Right ');
      if (!keys.length) out.append('—');
      for (const [m,f] of keys) {
        const sub = document.createElement('sub');
        sub.textContent = f;
        out.append(label(m), sub, ' ');
      }
    }
    state.run = requestAnimationFrame(frame);
  };
  const stop = performance.stop;
  performance.stop = function () {
    cancelAnimationFrame(state.run);
    playing.delete(this);
    el('lh').replaceChildren();
    el('rh').replaceChildren();
    outcome.textContent = state.rows[this.shown]?.summary ?? summary;
    return stop.call(this);
  };
  frame();
}
