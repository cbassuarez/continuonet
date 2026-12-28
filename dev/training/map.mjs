// Score coordinates come from the committed performance, never the speculative worker queue.
// All positions in a note are in quarter notes. Times are seconds on Performance.now.
const epsilon = 1e-9;

// Mirrors dev/upbeat.py when the caller has a saved score rather than the UI's upbeat().
function phaseOf(piece, bar) {
  const body = piece.finish && piece.notes.length > 1 ? piece.notes.slice(0, -1) : piece.notes;
  let time = 0, first = 0;
  for (const note of body) {
    time += note.dur;
    if (!note.barAfter) continue;
    first ||= time;
    if (first >= bar || (time - first) % bar) return 0;
  }
  return first && time >= 2 * bar && !(time % bar) ? bar - first : 0;
}

// Map the whole written score once per run. A single tied note can appear on both sides
// of a bar. Conversely a line break or a written-out repeat isn't necessarily a barline.
function written(piece, count, bar, phase, final) {
  const bars = [];
  let room = bar - phase, current;
  for (let index = 0; index < count + Number(final); ++index) {
    const { dur } = piece.notes[index];
    if (index === count && piece.passes !== 1) { current = null; room = bar - phase; }
    for (let from = 0; from < dur - epsilon;) {
      if (!current) {
        current = { measure: bars.length + 1, indices: [], parts: [], beats: 0 };
        bars.push(current);
      }
      const d = Math.min(dur - from, room);
      current.parts.push({ index, from, to: from + d });
      current.indices.push(index);
      current.beats += d;
      from += d;
      room -= d;
      if (room < epsilon) { room = bar; current = null; }
    }
  }
  return bars;
}

// Accept both Performance.bass triples and the ordered onset times of a saved take.
// Supply finished=lastSegment.last to distinguish an actual ending from a failed stream.
// Optional stops[i] is the true cut of slot i before a verified pause between readings.
export function targets({ piece, bass, rounds, length, closed, count, upbeat, finished = closed, stops }) {
  const notes = piece?.notes;
  if (!notes?.length || !bass?.length || !Number.isFinite(length) ||
      notes.some(n => !Number.isFinite(n.dur) || n.dur <= 0)) return [];
  const [top, bottom] = String(piece.meter).split('/').map(Number);
  const bar = 4 * top / bottom;
  if (!Number.isFinite(bar) || bar <= 0) return [];
  const pulse = (top > 3 && top % 3 === 0 ? 3 : 1) * 4 / bottom;
  const phase = upbeat ?? phaseOf(piece, bar);
  if (!Number.isFinite(phase) || phase < 0 || phase >= bar) return [];
  count ??= notes.length - Number(Boolean(piece.finish && notes.length > 1 && (phase || piece.passes !== 1)));
  if (!Number.isInteger(count) || count < 1 || count < notes.length - 1 || count > notes.length) return [];
  const passes = Array.isArray(rounds) ? rounds.length : rounds ??
    (Array.isArray(bass[0]) ? bass.at(-1)[2] : Math.floor(bass.length / count));
  const size = passes * count;
  if (!Number.isInteger(passes) || passes < 1 || bass.length < size || bass.length > size + 1) return [];
  const times = bass.map(row => Array.isArray(row) ? row[0] : row);
  times.push(length);
  if (bass.some((row, i) => !Number.isFinite(times[i]) || times[i] < 0 || times[i] >= times[i + 1] ||
      (Array.isArray(row) && (row[1] !== (i < size ? i % count : count) ||
       row[2] !== Math.min(passes, 1 + Math.floor(i / count)))))) return [];

  const body = written(piece, count, bar, phase, false);
  const tail = bass.length > size && count < notes.length;
  const last = tail ? written(piece, count, bar, phase, true) : body;
  const out = [];
  let previous, departure;
  for (let round = 1; round <= passes; ++round) {
    // The reader stores one tempo per bass event. Interpolate inside that event only.
    const at = (index, offset) => {
      const i = (round - 1) * count + index;
      const stop = stops?.[i] ?? times[i + 1];
      return times[i] + (stop - times[i]) * (offset / notes[index].dur);
    };
    for (const { measure, indices, parts, beats } of round === passes ? last : body) {
      const position = q => {
        for (const { index, from, to } of parts) {
          if (q <= to - from + epsilon) return at(index, Math.min(to, from + q));
          q -= to - from;
        }
      };
      const start = position(0), end = position(beats);
      const id = `r${round}-m${measure}`;
      if (previous) {
        const across = previous.round !== round;
        out.push({
          id: previous.id + '-' + id, kind: 'transition',
          round: previous.round, measure: previous.measure, nextRound: round, nextMeasure: measure,
          label: across ? `Round ${previous.round} → ${round}` : `Measures ${previous.measure} → ${measure}`,
          start: departure, at: start, end: position(Math.min(pulse, beats)),
          indices: [previous.indices.at(-1), indices[0]],
        });
      }
      previous = { id, kind: 'measure', round, measure, label: `Measure ${measure}`, start, end, indices, parts };
      out.push(previous);
      departure = position(Math.max(0, beats - pulse));
    }
  }
  if (finished && previous) {
    // A synthetic return can have a bass attack without a corresponding written note.
    out.push({ id: `r${passes}-ending`, kind: 'ending', round: passes, measure: previous.measure,
      label: 'Ending', start: previous.start, end: length, indices: previous.indices });
  }
  return out;
}

// Rectangles are in engrave() viewBox pixels, one per system fragment. Draw barlines
// last, so pressing a boundary takes precedence over pressing either adjacent measure.
export function geometry(image, all, round, ink = []) {
  if (!image?.columns || !all?.length) return [];
  // During a repeat the right hand repaints one bass column at a time. Keep the
  // original target (including its playback window) wherever older ink remains.
  const visible = new Set([round, ...ink]);
  const measures = new Map(), outgoing = new Map();
  for (const target of all) {
    if (!visible.has(target.round)) continue;
    const table = target.kind === 'measure' ? measures : outgoing;
    if (!table.has(target.round)) table.set(target.round, new Map());
    table.get(target.round).set(target.measure, target);
  }
  const regions = [], edges = [];
  const pitch = image.pitch;
  const rowBox = line => ({ line, y: line * pitch, height: Math.min(pitch, 232) });
  for (const measure of measures.get(round)?.values() ?? []) {
    let left;
    for (const { index, from, to } of measure.parts) {
      const column = image.columns[index];
      if (!column) continue;
      const owner = measures.get(ink[index])?.get(measure.measure) ?? measure;
      for (const p of column.parts) {
        const lo = Math.max(from, p.from), hi = Math.min(to, p.from + p.d);
        if (lo >= hi - epsilon) continue;
        // Historical notation can use one long sign where modern notation has ties.
        const x = p.from ? p.x : column.left ?? p.x;
        const px = q => x + (p.right - x) * (q - p.from) / p.d;
        if (left?.line !== p.line || left.id !== owner.id) {
          left = { ...owner, ...rowBox(p.line), x: px(lo), width: 0 };
          regions.push(left);
        }
        left.width = px(hi) - left.x;
      }
    }
    if (!left) continue;
    const target = outgoing.get(left.round)?.get(left.measure);
    if (!target) continue;
    const line = image.lines[left.line], end = left.x + left.width;
    const bar = line.barlines.find(x => Math.abs(x - end) < 4);
    const at = target.kind === 'ending' ? line.end ?? end : bar ?? (line.end != null && Math.abs(line.end - end) < 8 ? line.end : end);
    const width = Math.min(28, left.width * .75);
    const x = Math.max(0, at - width / 2);
    edges.push({ ...target, ...rowBox(left.line), x, width });
    // An outgoing repeat on the staff precedes the last pass's optional coda.
    if (target.kind === 'transition' && target.nextRound !== target.round) break;
  }
  // During a resize the previous system can briefly extend beyond the new
  // viewBox. Clip at the visible edge until the engraver wraps the notes.
  return [...regions, ...edges].map(box => ({
    ...box, width: Math.min(box.width, image.width - box.x),
  })).filter(box => box.width > 0);
}
