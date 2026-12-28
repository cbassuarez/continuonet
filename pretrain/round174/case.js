// Several strings excite one soundboard. Centers approximate peaks shared across the
// recorded plucks after masking string harmonics. Widths and coupling are listening controls.
function caseResponse(c, input, out) {
  const bridge = c.createGain(), body = c.createGain();
  input.connect(bridge);
  for (const [hz, width, weight] of [
    [83, 10, .46], [132, 12, .62], [163, 14, .53], [187, 13, .65], [229, 15, .57],
    [270, 17, .54], [336, 16, .48], [432, 19, .42], [540, 22, .32], [784, 25, .21],
  ]) {
    const mode = c.createBiquadFilter(), send = c.createGain();
    mode.type = 'bandpass';
    mode.frequency.value = hz;
    mode.Q.value = hz / width;
    send.gain.value = weight;
    bridge.connect(mode).connect(send).connect(body);
  }
  // Follow actual mean-square excitation of both channels. A bounded increase in coupling
  // lets several overlapping plucks feed the same modes without adding any new attacks.
  const square = c.createWaveShaper(), energy = c.createBiquadFilter(), drive = c.createWaveShaper();
  square.curve = Float32Array.from({ length: 4097 }, (_, i) => Math.min(1, 16 * (i / 2048 - 1) ** 2));
  energy.channelCountMode = 'explicit';
  energy.channelCount = 1;
  energy.type = 'lowpass';
  energy.frequency.value = 8;
  energy.Q.value = -6;
  drive.curve = Float32Array.from({ length: 4097 }, (_, i) => {
    const e = Math.max(0, i / 2048 - 1);
    return 2.65 * e ** 4 / (.11 ** 4 + e ** 4);
  });
  bridge.gain.value = 0;
  input.connect(square).connect(energy).connect(drive).connect(bridge.gain);
  body.connect(out);
}
