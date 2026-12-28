function releaseAt(buffer, row, at, width, loop) {
  const fs = buffer.sampleRate, x = buffer.getChannelData(0);
  const [a,b] = row.loop.map(v => Math.round(v*fs));
  const center = Math.round((row.release - width)*fs);
  const radius = Math.ceil(.65*fs / row.hz);
  const start = Math.floor(at*fs), n = Math.floor(width*fs);
  let best = -Infinity, bestAt = center, scale = 1, coherence = 0;
  for (let i = center - radius; i <= center + radius; i += 2) {
    let dot = 0, body = 1e-12, tail = 1e-12;
    for (let k = 0; k < n; k += 6) {
      const j = start + k;
      const p = x[loop && j >= b ? a + (j-a) % (b-a) : j], q = x[i+k];
      dot += p*q; body += p*p; tail += q*q;
    }
    const score = 2*dot / (body+tail);
    if (score > best) {
      best = score;
      bestAt = i;
      // Keep the natural decay. Only trim an ending louder than the bow
      // actually in motion, allowing 1.5 dB of swell and at most 12 dB trim.
      scale = Math.min(1, Math.max(.25, 1.19*Math.sqrt(body/tail)));
      coherence = 2*scale*dot/(body+scale*scale*tail);
    }
  }
  return [bestAt / fs, Math.max(0, coherence), scale];
}
