// A saved clock is separate from the furthest release ever heard.
export function bookmark(run) {
  const limit = Math.min(run.length, run.heardUntil);
  const at = run.playhead;
  return Number.isFinite(at) && at >= 0 && at <= limit ? at : limit;
}

export function labelAt(seconds) {
  const ticks = Math.round(seconds * 100);
  return Math.floor(ticks / 6000) + ':' +
    String(Math.floor(ticks / 100) % 60).padStart(2,'0') + '.' + String(ticks % 100).padStart(2,'0');
}

// Redraw each column in order. Jumping straight to 'at' would put all of
// the earlier upper notes over the current bass. Keep the original indices.
export function retrace(strike, written, from, run, piece, at) {
  const {notes, bass, length} = run;
  for (let i=1; i<bass.length && bass[i][0]<=at; i++) {
    strike(written,from,{notes,bass,length,now:bass[i][0]-.021},piece);
  }
  strike(written,from,{notes,bass,length,now:at},piece);
}

// Prepare the original instrument silently from the onset of the oldest
// sounding key. No restrike at the cursor and no advance past unheard notes.
export function cue(mine, take) {
  const at = take.resumeAt;
  if (!(at > 0 && at < take.length)) return;
  const notes = take.notes;
  let first = 0;
  while (first < notes.length && notes[first][1] < at && notes[first][2] <= at) ++first;
  const start = Math.min(at, notes[first]?.[1] ?? at);
  mine.start -= start;
  mine.next = first;
  mine.resumeAt = at;
  mine.shown = take.bass.findLastIndex(t => t <= at);
  const gain = mine.bus.gain, open = mine.start + at;
  gain.setValueAtTime(0, 0);
  gain.setValueAtTime(0, open);
  gain.linearRampToValueAtTime(1, open+.008);
}
