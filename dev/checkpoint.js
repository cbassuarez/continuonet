// Listen at the point where the lab commits a reading to its audio clock.
// Jobs running ahead of Play, including losing retries, are not performances.
import { Performance } from './audio.js';

const byId = id => document.getElementById(id);
const manifest = await (await fetch('./checkpoint.json')).json();
const trial = manifest.entry === 'reader.round022' ? await import('./trial.js') : null;
const seed = Number(new URL(location.href).searchParams.get('seed'));
export const fixedSeed = Number.isInteger(seed) && seed > 0 && seed <= 999999 ? seed : null;
const local = byId('local'), label = document.createElement('span');
local.append(label);
const short = manifest.model.slice(0, 9);
const native = trial || manifest.entry === 'reader.continuo';
const name = trial ? 'R022 · research' : native ? 'R021 · free placement, MR09' :
  (manifest.model === manifest.release ? 'Site release' : 'Local player');
byId('local-model').textContent = [name, manifest.entry, manifest.engine, short].join(' · ');
byId('local-mode').textContent = (fixedSeed ? `One-round plays start at seed ${fixedSeed}. ` :
  'Each Play draws a new seed. ') + (native ? 'Choose harpsichord, Mixed and Florid. ' : '') +
  'Share keeps the entire take in a local link.';
label.textContent = ' · ' + short;

function example(title, b, k = 'Cm', q = 76, i = 'harpsichord', seed = 71102) {
  const a = document.createElement('a');
  a.textContent = title;
  const score = new URLSearchParams({ k, m: '4/4', n: 1, s: 71102, b, i, r: 'mixed', e: 1, q,
    t: k === 'C' ? 'auto' : 'micro', c: 'key' });
  a.href = '?seed=' + seed + '#' + score;
  byId('local-examples').append(a);
  a.addEventListener('click', () => byId('checkpoint').hidePopover());
  return a.hash;
}
example('A♭ → G major', 'C3*2 F2:6*2 | Ab2:763*2 G2:85n3*2');
example('A♭ → G minor', 'C3*2 F2:6*2 | Ab2:763*2 G2:853*2');
const cadence = 'C3*4 | F3*4 | G3*4 | C3*4';
const start = example('C major', cadence, 'C', 78);
if (native && !trial) {
  example('C major with ornament', cadence, 'C', 78, 'harpsichord', 71105);
  if (!location.hash) history.replaceState(history.state, '', start);
}
if (!native) example('Organ', 'C3*2 F2:6*2 | Ab2:763*2 G2:85n3*2', 'Cm', 76, 'organ');
if (fixedSeed) {
  byId('local-random').hidden = false;
  byId('local-random').addEventListener('click', event => {
    event.currentTarget.href = location.pathname + location.hash;
  });
}

const warning = byId('local-error'), status = byId('local-reading'), download = byId('local-export');
window.addEventListener('player-error', ({detail}) => {
  warning.textContent = 'Last player request failed. ' + detail;
  warning.hidden = false;
  label.textContent = ' · check settings';
});
let latest, segments;
const add = Performance.prototype.add;
Performance.prototype.add = function (reading, options) {
  if (trial && reading.contacts) reading.notes.forEach((row, i) => { row.contact = reading.contacts[i]; });
  const result = add.call(this, reading, options);
  if (this !== latest) {
    latest = this;
    segments = [];
  }
  const { seed, sha256, input } = reading;
  segments.push({ seed, midiSHA256: sha256, input, entry: reading.entry, reason: reading.reason,
    trace: reading.trace, ...options });
  if (trial) trial.observe(this, reading, options);
  const title = input ? `Seed ${seed}` : 'Saved replay';
  const summary = `${title} · ${this.notes.length} scheduled keys`;
  warning.hidden = true;
  label.textContent = ' · ' + title.toLowerCase();
  status.textContent = summary + (input ? ` · ${reading.entry || manifest.entry} · MIDI ${sha256.slice(0, 12)}` : ' · no model call');
  download.hidden = false;
  return result;
};
download.href = '#';
download.addEventListener('click', () => {
  // Snapshot after the site's own cuts, registration and rest/solo edits. Early stops may leave future notes.
  const { notes, bass, length, rounds } = latest;
  const contacts = trial ? notes.map(n => n.contact && {...n.contact, offset:n.offset}) : undefined;
  const body = JSON.stringify({ manifest, segments, notes, contacts, bass, length, rounds });
  const url = URL.createObjectURL(new Blob([body], {type: 'application/json'}));
  download.href = url;
  download.download = `continuonet-${short}-${segments.at(-1).seed ?? 'replay'}.json`;
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});
