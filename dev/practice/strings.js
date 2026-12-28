// Local research voices. Temperament comes from the same Scala map as the two keyboards.
const cents = [0, 76.048999, 193.156857, 310.264715, 386.313714, 503.421572,
  579.470571, 696.578428, 772.627428, 889.735285, 1006.843143, 1082.892142];
export function frequency(m) {
  return 415 * 2 ** (Math.floor(m / 12) - 5 + (cents[m % 12] - cents[9]) / 1200);
}

// The same tied fret crosses the six stopped strings. Choose its position by
// least squares in cents against the keyboard, once for the instrument.
// Playing one pitch on two courses can therefore give different intonation.
const tunings = {viol: [62,57,52,48,43,38]};
const frets = {};
for (const [kind, courses] of Object.entries(tunings)) {
  frets[kind] = Array.from({length: 8}, (_, f) =>
    2 ** (courses.slice(0, 6).reduce((s,m) => s + Math.log2(frequency(m + f) / frequency(m)), 0) / 6));
}
export function sounding(kind, key, course) {
  if (!course) return frequency(key); // old takes and keyboard entry
  const open = tunings[kind][course - 1], fret = key - open;
  if (!(fret >= 0 && fret <= 7)) throw Error('Unreachable string position');
  return frequency(open) * frets[kind][fret];
}

function register(kind, m) {
  for (const shift of [0,-12,12,-24,24]) {
    const k = m + shift;
    if (tunings[kind].some(base => k >= base && k <= base + 7)) return k;
  }
  throw Error('Outside the fingerboard');
}

function gesture(tag) {
  if (tag <= 1) return {course: 0, layer: 1, legato: false, open: false};
  return {course: (tag >> 1) & 7, layer: (tag >> 4) & 3, legato: Boolean(tag & 64),
          open: Boolean(tag & 128), tasto: Boolean(tag & 256)};
}

const layers = ['p', 'mf', 'f'];
export function sample(rows, g) {
  // A documented playing position outranks a generic take. Unknown positions stay unknown.
  let value = Infinity, choice;
  for (const row of rows) {
    if ((row.technique === 'tasto') !== Boolean(g.tasto)) continue;
    if (g.tasto && (row.course !== g.course || layers[g.layer] !== row.layer)) continue;
    const same = g.course && row.course === g.course;
    const mismatch = g.course && (row.course || row.recordedCourse) && !same;
    const cost = Math.abs(layers.indexOf(row.layer) - g.layer) * 2 +
      (same ? -2.2 : mismatch ? 2.8 : 0) + (row.open && !g.open ? 1.5 : 0);
    if (cost < value) { value = cost; choice = row; }
  }
  if (!choice) throw Error('No compatible recorded stroke');
  return choice;
}

// Find the matching phase of this very bow's recorded release. The reference
// runs through the sustain loop when a held note crosses a splice.
function releaseAt(buffer, row, at, width, loop) {
  const fs = buffer.sampleRate, x = buffer.getChannelData(0);
  const [a,b] = row.loop.map(v => Math.round(v*fs));
  const center = Math.round((row.release - width)*fs);
  const radius = Math.ceil(.65*fs / row.hz);
  const start = Math.floor(at*fs), n = Math.floor(width*fs);
  let best = -Infinity, bestAt = center;
  for (let i = center - radius; i <= center + radius; i += 2) {
    let dot = 0, sum = 1e-12;
    for (let k = 0; k < n; k += 6) {
      const j = start + k;
      const p = x[loop && j >= b ? a + (j-a) % (b-a) : j], q = x[i+k];
      dot += p*q; sum += p*p + q*q;
    }
    const score = 2*dot / sum;
    if (score > best) { best = score; bestAt = i; }
  }
  return [bestAt / fs, Math.max(0, best)];
}

export class Strings {
  constructor(c, kind) {
    this.c = c;
    if (kind !== 'viol') throw Error('Unknown bowed instrument');
    this.kind = kind;
    this.ready = new Map();
    this.pending = new Map();
    this.ringing = new WeakMap();
    this.base = new URL('./recorded/' + kind + '/', import.meta.url);
  }
  async get(name) {
    const file = await fetch(new URL(name, this.base));
    if (!file.ok) throw Error('Recording missing for ' + this.kind);
    return file;
  }
  async load(keys) {
    this.manifest ??= this.get('manifest.json').then(r => r.json()).catch(e => {
      this.manifest = null; throw e;
    });
    this.notes = (await this.manifest).notes;
    const files = new Set([...keys].flatMap(m => this.notes[register(this.kind, m)].map(row => row.file)));
    await Promise.all([...files].map(name => {
      if (!this.pending.has(name)) {
        const job = this.get(name).then(f => f.arrayBuffer()).then(b => this.c.decodeAudioData(b))
          .then(b => { this.ready.set(name,b); }).catch(e => { this.pending.delete(name); throw e; });
        this.pending.set(name, job);
      }
      return this.pending.get(name);
    }));
  }
  note(m, on, off, bus, tag=0) {
    if (off <= on) return;
    const g = gesture(tag), c = this.c;
    const key = register(this.kind, m);
    const row = sample(this.notes[key], g);
    const buffer = this.ready.get(row.file);
    const rate = sounding(this.kind, key, g.course) / row.hz;
    const duration = off - on;
    // Strong push, light return. These small within-layer differences are a
    // performance decision. The sampled strokes have no verified direction tag.
    const returning = tag & 1;
    const level = row.gain * (returning ? 1.38 : 1.49) * 1.26 ** (g.layer - layers.indexOf(row.layer));
    // A new finger or another bow on one course takes its previous string out
    // of free vibration. Another course, another take and the room ring on.
    const contact = c.createGain();
    contact.connect(bus);
    if (g.course) {
      if (!this.ringing.has(bus)) this.ringing.set(bus,new Map());
      const same = this.ringing.get(bus);
      const previous = same.get(g.course);
      if (previous) previous.gain.setTargetAtTime(0,on,g.legato ? .008 : .004);
      same.set(g.course,contact);
    }
    function voice(time, offset) {
      const node = c.createBufferSource(), amp = c.createGain();
      node.buffer = buffer;
      node.playbackRate.value = rate;
      node.connect(amp).connect(contact);
      node.onended = () => amp.disconnect();
      node.start(time,offset);
      return [node,amp.gain];
    }
    // A slurred finger change starts within a moving bow. A new bow keeps
    // its actual attack. Short notes must reach speech before their release.
    const attack = row.attack || 0;
    const speak = Math.min(.050,Math.max(0,(row.settle || attack) - attack) * .45);
    const offset = g.legato ? row.loop[0] :
      Math.max(0, attack - Math.min(.026, duration*.2)*rate + speak*Math.max(0,1-duration/.28));
    const [v,amp] = voice(on,offset);
    amp.setValueAtTime(0,on);
    amp.linearRampToValueAtTime(level, on + Math.min(duration*.18, g.legato ? .018 : offset ? .005 : .001));
    const [a,b] = row.loop;
    const loop = offset + duration*rate >= b;
    if (loop) { v.loopStart = a; v.loopEnd = b; v.loop = true; }
    const width = Math.min(.055,duration*.38);
    const begin = off-width;
    const [tail, correlation] = releaseAt(buffer, row, offset+(begin-on)*rate, width*rate, loop);
    const [,out] = voice(begin,tail);
    // Power-preserving crossfade compensates only for the uncorrelated fraction.
    const left = new Float32Array(33), right = new Float32Array(33);
    for (let j = 0; j <= 32; j++) {
      const f = .5-.5*Math.cos(j*Math.PI/32);
      const gain = level / Math.sqrt(1-2*(1-correlation)*f*(1-f));
      left[j] = gain*(1-f); right[j] = gain*f;
    }
    amp.setValueCurveAtTime(left,begin,width);
    out.setValueCurveAtTime(right,begin,width);
    v.stop(off);
    // A released finger damps the vibrating length. An open course can
    // keep its recorded decay until its next contact.
    if (!g.open) {
      const damping = Math.min(.055,(row.decay || .15)*.3);
      out.setTargetAtTime(0,off+.0001,damping);
    }
    return row.file;
  }
}

// The near wall and floor arrive before the existing diffuse tail. Trim the summed return,
// and soften only the top octave of the mix. Preserve the original relative sample gains.
export function chamber(c, into, dry, squeeze) {
  const tone = c.createBiquadFilter();
  tone.type = 'highshelf';
  tone.frequency.value = 4800;
  tone.gain.value = -1.65;
  dry.gain.value = .98;
  into.connect(tone).connect(dry).connect(squeeze);
  for (const [time, pan, gain] of [[.0087, -.52, .089], [.0133, .46, .072], [.0191, -.14, .044]]) {
    const delay = c.createDelay(.05), bounce = c.createGain(), scatter = c.createStereoPanner();
    delay.delayTime.value = time;
    scatter.pan.value = pan;
    bounce.gain.value = gain;
    tone.connect(delay).connect(scatter).connect(bounce).connect(squeeze);
  }
}
