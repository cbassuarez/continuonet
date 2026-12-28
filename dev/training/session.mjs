// Only mounted on the loopback training server. Browser history and Share
// contain the ordinary score/take, never a run identifier, label or note.
import { targets } from './map.mjs';
import { mount } from './ui.mjs';
import { bookmark, labelAt } from './position.mjs';

const manifest = await (await fetch('./checkpoint.json')).json();
const { checkpoint, model } = manifest;
async function api(path, options) {
  const response = await fetch('/api/training/' + path, options);
  const body = await response.json();
  if (!response.ok || !body.ok) throw new Error(body.error || 'Could not save locally');
  return body;
}

export function training({ restore, replay, play, showRound, showPosition }) {
  const ui = mount();
  const tools = document.getElementById('training-tools');
  const history = document.createElement('select'), status = document.createElement('span');
  const again = document.createElement('button'), retry = document.createElement('button');
  history.setAttribute('aria-label', 'Open a saved training take');
  status.setAttribute('role', 'status');
  again.type = retry.type = 'button';
  again.textContent = 'Replay';
  again.title = 'Replay these exact keys and times without drawing a new seed';
  retry.textContent = 'Retry save';
  retry.hidden = true;
  const position = document.createElement('span'), fresh = document.createElement('button');
  fresh.textContent = 'New take';
  fresh.type = 'button';
  fresh.onclick = () => { if (!clock && !loading) play(); };
  position.id = 'tr-position';
  position.hidden = fresh.hidden = true;
  tools.append(history, again, fresh, position, status, retry);

  const pending = new Set(), summaries = new Map();
  let active, clock, image, ink = [], time = 0, loading = false, message = '';
  function choices() {
    history.replaceChildren(new Option('Saved takes' + (summaries.size ? ' (' + summaries.size + ')' : ''), ''));
    for (const item of [...summaries.values()].sort((a,b) => b.updatedAt.localeCompare(a.updatedAt))) {
      const at = new Date(item.createdAt).toLocaleTimeString([], {hour:'2-digit',minute:'2-digit',second:'2-digit'});
      history.add(new Option([at, item.title, item.marked + ' marked'].join(' · '), item.runId));
    }
  }
  function canResume() {
    return !!active?.revision && !clock && time > 0 && time < active.run.length-.001;
  }
  function report() {
    fresh.hidden = position.hidden = !canResume();
    fresh.disabled = loading;
    if (!position.hidden) {
      const text = 'Paused at ' + labelAt(time);
      if (position.textContent !== text) position.textContent = text;
    }
    const failed = [...pending].find(s => s.error);
    retry.hidden = !failed;
    const text = failed ? 'Unsaved · ' + failed.error : message || (pending.size ? 'Saving…' :
      active?.revision ? 'Saved locally' : 'Local only');
    if (status.textContent !== text) status.textContent = text;
    again.disabled = !active || !!clock || loading;
    history.disabled = !!clock || loading || !!pending.size || summaries.size === 0;
  }
  choices();
  api('runs').then(({runs}) => {
    for (const row of runs) if (row.checkpoint === checkpoint && row.model === model && !summaries.has(row.runId))
      summaries.set(row.runId, row);
    choices(); report();
  }).catch(error => { message = 'History unavailable'; console.warn(error); report(); });

  // Serialize saves per take. A late acknowledgement may never mark a more
  // recent edit clean. A failed write stays visible even after a fresh Play.
  async function flush(s) {
    if (s.saving || !pending.has(s)) return;
    s.saving = true;
    s.error = '';
    report();
    try {
      while (pending.has(s)) {
        const {runId, revision, run, marks} = s;
        const body = JSON.stringify({runId, revision, checkpoint, run, marks});
        const row = await api('save', {
          method: 'POST', headers: {'Content-Type':'application/json'}, body,
          keepalive: body.length < 15000,
        });
        summaries.set(runId, row);
        if (revision === s.revision) pending.delete(s);
      }
      choices();
    } catch (error) {
      s.error = error.message;
    } finally {
      s.saving = false;
      report();
    }
  }
  function dirty(s, delay = 0) {
    pending.add(s);
    s.revision++;
    clearTimeout(s.timer);
    s.timer = setTimeout(() => flush(s), delay);
    report();
  }
  retry.onclick = () => pending.forEach(flush);
  window.addEventListener('beforeunload', event => {
    if (pending.size) { pending.forEach(flush); event.preventDefault(); event.returnValue = true; }
  });
  document.addEventListener('visibilitychange', () => { if (document.hidden) pending.forEach(flush); });

  function paint() {
    const s = active, run = s?.run;
    let round = run?.rounds.length || 1;
    while (round > 1 && run.rounds[round - 1] > time) --round;
    ui.update({
      image, ink, time, round, run, busy: !!clock,
      review(number) { if (!clock && run) showRound(run, number); },
      playing: !!clock && clock.instrument.context.state === 'running',
      runId: s?.runId ?? null, targets: run?.targets ?? [], marks: s?.marks ?? {},
      save(target, {rating, note}) {
        if (!s || s !== active || target.kind !== 'lasso' || !target.noteIndices.length) return;
        const before = s.marks[target.id];
        if (rating || note.trim()) {
          run.targets = before ? run.targets.map(t => t.id === target.id ? target : t) : [...run.targets, target];
          s.marks[target.id] = {rating, note};
        } else {
          run.targets = run.targets.filter(t => t.id !== target.id);
          delete s.marks[target.id];
        }
        message = '';
        dirty(s, before?.rating === rating ? 160 : 0);
        paint();
      },
    });
    report();
  }

  function advance() {
    const {run, marks} = active, before = run.heardUntil;
    time = Math.min(run.length, Math.max(clock.resumeAt || 0, clock.now));
    run.playhead = time;
    run.heardUntil = Math.max(before, time);
    // A live mark may have been saved before its measure finished.
    if (time > before && run.targets.some(t => marks[t.id] && t.end > before && t.end <= time)) dirty(active);
  }
  function follow(performance) {
    if (clock === performance) return;
    clock = performance;
    if (!performance.resumeAt) ink = [];
    time = performance.resumeAt || 0;
    const timer = setInterval(() => {
      if (clock !== performance) return;
      advance();
      paint();
    }, 100);
    performance.trainingStop = () => {
      clearInterval(timer);
      if (clock !== performance) return;
      advance();
      clock = null;
      const {run} = active;
      run.completed = !!run.finished && run.heardUntil >= run.length - .001;
      if (active.revision) dirty(active);
      paint();
    };
  }
  function begin(piece, count, upbeat, title, source) {
    message = '';
    active = {
      runId: crypto.randomUUID(), revision: 0, marks: {},
      run: { piece: structuredClone(piece), source, count, upbeat, segments: [], stops: [],
        title: title || piece.key + ' · ' + piece.meter, heardUntil: 0,
        adapter: manifest.bridge, session: manifest.session, completed: false },
    };
  }
  function capture(performance, last) {
    const {notes, bass, rounds, length, closed} = performance;
    const {run} = active;
    Object.assign(run, {notes, bass, rounds, length, closed, finished: last});
    run.stops[bass.length - 1] = length;
    // A stream only appends contacts. Keep each saved lasso in the original
    // index space while the measure and ending map grows around it.
    const retained = (run.targets ?? []).filter(t => t.kind === 'lasso');
    run.targets = [...targets(run), ...retained];
    follow(performance);
    advance();
    if (active.revision) dirty(active);
    paint();
  }
  history.onchange = async () => {
    const id = history.value;
    if (!id || loading || clock || pending.size) return;
    const before = active;
    loading = true;
    report();
    try {
      const row = await api('runs/' + id);
      if (clock || active !== before || pending.size) return;
      if (row.checkpoint !== checkpoint || row.model !== model) throw new Error('Player changed');
      const at = bookmark(row.run);
      const partial = at > 0 && at < row.run.length-.001;
      const column = partial ? row.run.bass.findLast(b => b[0] <= at)?.[1] : 0;
      restore(row.run.piece, column ?? 0);
      active = row;
      time = at;
      paint();
      if (partial) showPosition(row.run, at);
      else showRound(row.run, 1 + row.run.rounds.findLastIndex(t => t <= time));
    } catch (error) { message = error.message; }
    finally { loading = false; history.value = ''; report(); }
  };
  function playSaved(resumeAt) {
    if (!active || clock) return;
    const {notes, bass, length, rounds} = active.run;
    // The native replay path accepts floating point seconds. Do not round to
    // the 5 ms sharing format or silently drop earlier rounds.
    return replay({notes, bass: bass.map(b => b[0]), length, rounds: rounds.length,
                   trainingRun: active.runId, resumeAt});
  }
  again.onclick = () => playSaved(0);
  report();
  return {
    canResume,
    resume() { if (canResume()) return playSaved(time); },
    draw(layout) { image = layout; paint(); },
    inscribed(written) {
      const next = written.map(column => column?.round);
      if (next.length === ink.length && next.every((n,i) => ink[i] === n)) return;
      ink = next;
      paint();
    },
    clear() { ink = []; active = null; time = 0; message = ''; paint(); },
    join(performance, reading, options, piece, upbeat, title) {
      if (clock !== performance) begin(piece, options.count, upbeat, title, 'generated');
      const {input, seed, sha256, trace, join29} = reading;
      active.run.segments.push({ ...options, input, seed, sha256, trace, join29,
        start: active.run.segments.at(-1)?.end ?? 0, end: performance.length });
      capture(performance, options.last);
    },
    listen(performance, take, piece, count, upbeat, title) {
      if (active && take.trainingRun === active.runId) {
        follow(performance);
        paint();
      } else {
        // An imported share or a truncated ordinary replay has no proven
        // checkpoint. Keep any annotations apart from generated examples.
        begin(piece, count, upbeat, title, 'replay');
        capture(performance, true);
      }
    },
  };
}
