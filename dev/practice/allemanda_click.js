// One measured discontinuity in the ordinary fifth-course A2, not a bow change.
// Frame numbers refer to the 44.1 kHz take. Use the flanking cycles of the
// same bow. A cosine blend has zero slope at both untouched outer anchors.
async function decodeBowSample(context, name, bytes) {
  if (name !== 'viol-ordsulG-Gs2-mf.flac') return context.decodeAudioData(bytes);
  let verified = false;
  try {
    // decodeAudioData can detach its argument. Verify the bytes first.
    const hash = new Uint8Array(await globalThis.crypto.subtle.digest('SHA-256', bytes));
    verified = Array.from(hash, x => x.toString(16).padStart(2, '0')).join('') ===
      'ad56fe2e22cd52ade8f9f1c0566b46ef16c9338853f0b650957d4f2bea876156';
  } catch {
    // No verified bytes on this device. Retain the existing decoder.
  }
  const original = await context.decodeAudioData(bytes);
  if (!verified || original.numberOfChannels !== 1) return original;
  const fs = original.sampleRate, ratio = fs / 44100;
  if (![44100,48000,88200,96000].includes(fs) ||
      Math.abs(original.length - 192717*ratio) > 1) return original;
  const x = original.getChannelData(0);
  const frame = t => Math.round(t*ratio);
  if (!(x[frame(67883)] > .4 && x[frame(67904)] < -.4 && x[frame(67940)] > -.2))
    return original;

  const output = context.createBuffer(1, original.length, fs);
  const y = output.getChannelData(0);
  y.set(x);
  const at = i => {
    const left = Math.floor(i);
    return x[left] + (i-left)*(x[left+1]-x[left]);
  };
  const rise = u => .5-.5*Math.cos(Math.PI*Math.max(0,Math.min(1,u)));
  // Two steps bracket [67888,67932). Include a short shoulder on either
  // side. If decode resampled the waveform, also cover its filter ringing.
  const guard = fs === 44100 ? 0 : 24;
  const start = 67887 - guard, stop = 67932 + guard;
  for (let i=frame(start-17)+1; i<frame(stop+17); i++) {
    const t = i/ratio;
    const weight = rise(Math.min(t-start+17,stop+17-t)/17);
    const alpha = rise((t-67887)/45);
    const before = at(i-425*ratio), after = at(i+424*ratio);
    y[i] = x[i] + weight*(before + alpha*(after-before) - x[i]);
  }
  return output;
}
