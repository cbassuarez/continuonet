// A brief broadband noise in the exposed part of a single recording.
// Restrict the repair to that exact file. Operate in source time before
// extending the bow. The original buffer remains available to short notes.
function softenTransient(sample, src, output, fs) {
  if (sample !== 'd824528edd21943fae364005d31485270673d53b6634cc34bf929b767f887bea') return;
  const center = Math.round(3.239*fs), radius = Math.round(.022*fs);
  // Zero-phase 4 kHz low pass, with a 44 ms raised cosine on the gain
  // of the complementary high band. Leave 26% of it at the peak.
  const n = Math.round(.0015*fs), scale = 8000/fs;
  const weights = new Float64Array(n+1);
  let sum = scale;
  for (let k=1; k<=n; k++) {
    weights[k] = Math.sin(Math.PI*scale*k)/(Math.PI*k)*(.5+.5*Math.cos(Math.PI*k/n));
    sum += 2*weights[k];
  }
  for (let i=center-radius+1; i<center+radius; i++) {
    let low = scale*src[i];
    for (let k=1; k<=n; k++) low += weights[k]*(src[i-k]+src[i+k]);
    const trim = .37*(1+Math.cos(Math.PI*(i-center)/radius));
    output[i] = src[i] + trim*(low/sum-src[i]);
  }
}
