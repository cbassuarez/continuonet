// A new stop on a moving bow enters a different recording at its loop.
// Estimate how much of a new accent that would introduce. Keep the dynamics
// and release of each recording, including the previous stroke's actual tail.
const bowBody = new WeakMap();
function bodyRms({buffer, row, offset, rate, level, ending}, start, end) {
  const fs = buffer.sampleRate, x = buffer.getChannelData(0);
  const [a,b] = row.loop.map(v => Math.round(v * fs));
  let sum = 0, count = 0;
  // Sample the body and its phase-matched release at the same register.
  for (let t = start; t < end; t += 3/fs) {
    let j = Math.floor((offset + t*rate)*fs);
    if (j >= b) j = a + (j-a) % (b-a);
    let y = level * x[j];
    if (ending && t >= ending.at) {
      const {at, width, tail, left, right} = ending;
      const i = Math.round((t-at)/width * (left.length-1));
      const k = Math.floor((tail + (t-at)*rate)*fs);
      y = left[i]*x[j] + right[i]*x[k];
    }
    sum += y*y;
    count++;
  }
  return Math.sqrt(sum/count);
}

function slurEntry(previous, contact, now) {
  const prior = bowBody.get(previous);
  bowBody.set(contact, now);
  if (!prior || !(now.tag & 64) || now.key === prior.key ||
      (now.tag ^ prior.tag) & 1 || now.duration < .160 || prior.duration < .150 ||
      now.on < prior.off || now.on-prior.off > .035) return 1;
  const before = bodyRms(prior, prior.duration-.080, prior.duration);
  const after = bodyRms(now, .030, Math.min(.140, now.duration-.055));
  if (!(before > 1e-6 && after > 1e-6)) return 1;
  // Allow 1.25 dB of growth, trim at most 3 dB. Preserve a deliberate
  // change of dynamic layer. Do not raise a fading note or feed the new
  // attenuation back into the next contact.
  const layers = ((now.tag >> 4) & 3) - ((prior.tag >> 4) & 3);
  const rise = 10 ** (1.25/20) * 1.26 ** Math.max(0, layers);
  return Math.min(1, Math.max(10 ** (-3/20), rise*before/after));
}

function resumeBow(amp, level, entry, on, duration) {
  if (entry === 1) return;
  const end = Math.min(.245, duration-.060);
  amp.setValueAtTime(level*entry, on+.045);
  for (let i=1; i<=8; i++) {
    const f = .5-.5*Math.cos(i*Math.PI/8);
    amp.linearRampToValueAtTime(level*(entry+(1-entry)*f), on+.045+(end-.045)*i/8);
  }
}
