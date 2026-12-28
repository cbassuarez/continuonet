// Training overlay only. A note is an entry of the actual committed schedule,
// never a pitch guessed from the staff, or a position in the current round.
const schedules = new WeakMap();
const unique = (map, key, value) => map.set(key, map.has(key) ? null : value);
const keyOf = row => JSON.stringify(row);

function schedule(run) {
  if (!run?.notes || !run.bass || !run.rounds?.length) return;
  let s = schedules.get(run);
  const { notes, bass } = run;
  if (!s || s.notes !== notes || s.bass !== bass || s.n > notes.length || s.k > bass.length) {
    s = { notes, bass, n: 0, k: 0, refs: new Map(), copies: new Map(), starts: new Map(), columns: new Map() };
    schedules.set(run, s);
  }
  // Performance.add appends, never re-sorts an issued prefix. A saved-round
  // review filters those same rows. A full replay creates fresh row objects.
  while (s.n < notes.length) {
    const i = s.n++, row = notes[i];
    unique(s.refs, row, i);
    unique(s.copies, keyOf(row), i);
    unique(s.starts, row[0] + '/' + row[1], i);
  }
  while (s.k < bass.length) {
    const [at, column, round] = bass[s.k++];
    unique(s.columns, round + '/' + column, at);
  }
  return s;
}

function roundAt(run, t) {
  const i = run.rounds.findLastIndex(start => start <= t);
  return i < 0 ? null : i + 1;
}

export function contactOf(run, contact) {
  const s = schedule(run);
  if (!s || !Array.isArray(contact)) return;
  const index = s.refs.has(contact) ? s.refs.get(contact) : s.copies.get(keyOf(contact));
  if (!Number.isInteger(index)) return;
  // strike() advances the bass by 20 ms for the display. The note's actual
  // attack can still precede that change. Read the issued round from its time.
  const round = roundAt(run, s.notes[index][1]);
  if (round) return { index, round };
}

export function bassOf(run, column, round, pitch) {
  const s = schedule(run);
  if (!s || !Number.isInteger(round) || !Number.isInteger(pitch)) return;
  const at = s.columns.get(round + '/' + column);
  if (!Number.isFinite(at) || roundAt(run, at) !== round) return;
  const index = s.starts.get(pitch + '/' + at);
  // There is no hand field on a browser note. If two strikes could be the
  // written bass, or a rest/omission has no attack, do not tag the sign.
  if (Number.isInteger(index)) return { index, round };
}

export function tagBass(staff, written, run, pitchAt) {
  for (const node of staff.querySelectorAll('[data-bass-column]')) {
    const column = Number(node.dataset.bassColumn);
    const round = written[column]?.round;
    const hit = round && run && bassOf(run, column, round, pitchAt(column));
    if (hit) {
      node.dataset.noteIndex = String(hit.index);
      node.dataset.round = String(hit.round);
    } else {
      delete node.dataset.noteIndex;
      delete node.dataset.round;
    }
  }
}

export function tagUpper(written, run) {
  for (const column of written) {
    if (column) for (const mark of column) mark.scheduleHit = contactOf(run, mark.contact);
  }
}
