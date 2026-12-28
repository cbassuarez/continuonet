// The installed samples blend the last 105 ms before loopEnd back to
// loopStart. The sidecar holds the original 160 ms at exactly that position.
// Both come from the same isolated recording, trimmed identically.
const continuous = new WeakMap();
export function sustainInfo(buffer) {
  return continuous.get(buffer) ?? null;
}

async function loadSustain(player) {
  if (!player.sustainLoad) {
    const get = name => player.get(name);
    player.sustainLoad = Promise.all([
      get('sustain.json').then(r => r.json()),
      get('sustain.wav').then(r => r.arrayBuffer()).then(b => player.c.decodeAudioData(b))
    ]).then(([map, sound]) => {
      if (sound.numberOfChannels !== 1 ||
          Math.abs(sound.duration - map.patch/map.fs*Object.keys(map.files).length) > .0001) {
        throw Error('Incorrect bow restoration bank');
      }
      player.sustain = {map, sound, cache:new Map()};
    }).catch(e => { player.sustainLoad = null; throw e; });
  }
  return player.sustainLoad;
}

function sustainStroke(bank, context, row, buffer, offset, rate, duration, savedSpan) {
  // Choose the source span on the same time grid as the take. The two
  // endpoint roundings can change the physical duration by up to 5 ms.
  // The actual scheduling and release search retain full precision.
  const limit = offset + savedSpan*rate;
  const shortest = limit - .005*rate;
  const [from,b] = row.loop;
  if (shortest <= b || !bank || Math.abs(savedSpan-duration) > .005001) return;
  const {map, sound, cache} = bank;
  const meta = map.files[row.file], fs = buffer.sampleRate;
  if (!meta || row.sha256 !== meta.sample || fs !== sound.sampleRate ||
      fs % 100 || buffer.numberOfChannels !== 1) return;
  const frames = x => Math.round(x*fs/map.fs);
  // Use the untouched wave whenever possible. Otherwise add one section
  // in the settled bow. Decline if it cannot save any repeated time.
  const need = limit+.025-row.release;
  const width = frames(map.width);
  const splice = need <= 0 ? null : meta.options.find(o => {
    const added = (frames(o.end)-frames(o.start))/fs;
    return added >= need && added < shortest-b &&
      frames(o.start)-width > (offset+.10)*fs;
  });
  if (need > 0 && !splice) return;
  const id = row.file + '/' + (splice ? splice.end+'-'+splice.start : 'raw');
  let output = cache.get(id);
  if (!output) {
    const start = frames(meta.patch), count = frames(map.patch), index = meta.index*count;
    const begin = splice ? frames(splice.start) : 0;
    const end = splice ? frames(splice.end) : 0;
    const extra = end-begin;
    const src = buffer.getChannelData(0), insert = sound.getChannelData(0);
    if (index+count > insert.length || start+count > src.length) return;
    output = context.createBuffer(1, src.length+extra, fs);
    const x = output.getChannelData(0);
    x.set(src);
    x.set(insert.subarray(index,index+count),start);
    // The first 25 ms and final 30 ms are the same recording on both
    // sides. Decode resampling can move them by a fraction of a frame.
    // Crossfade only in these margins, outside the recovered loop join.
    const margin = Math.round(.012*fs);
    for (let j=0; j<margin; j++) {
      const w = .5-.5*Math.cos(Math.PI*j/(margin-1));
      const a = start+j, b = start+count-1-j;
      x[a] = src[a]+w*(x[a]-src[a]);
      x[b] = src[b]+w*(x[b]-src[b]);
    }
    if (splice) {
      // Capture both sides before the in-place move. The cosine blend
      // reaches each endpoint with zero slope. Compensate only the
      // uncorrelated part of the two waveforms, at most about 0.2 dB.
      const old = x.slice(end-width,end);
      const next = x.slice(begin-width,begin);
      x.copyWithin(end,begin,src.length);
      for (let i=0; i<width; i++) {
        const w = .5-.5*Math.cos(Math.PI*i/(width-1));
        const g = 1/Math.sqrt(1-2*(1-splice.correlation)*w*(1-w));
        x[end-width+i] = g*((1-w)*old[i] + w*next[i]);
      }
    }
    continuous.set(output,{file:row.file,extension:extra/fs,
      seam:splice ? (end-width)/fs : null, width:splice ? width/fs : 0});
    // Sounding notes retain their own AudioBuffer references.
    if (cache.size >= 12) cache.delete(cache.keys().next().value);
    cache.set(id,output);
  }
  const extension = continuous.get(output).extension;
  const release = row.release + extension;
  // Both the release search and a subsequent slur see the waveform that
  // actually sounded. The new boundary lies beyond the playing contact.
  return {buffer:output, row:{...row, loop:[from,release],release,seconds:output.duration}};
}
