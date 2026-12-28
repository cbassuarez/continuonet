// Local listening notes. The overlay is a sibling of the two SVG staves in
// the same scrolling grid cell. Neither engraving nor playback is modified.
import { geometry } from './map.mjs';

const svg = (name, attrs = {}) => {
  const node = document.createElementNS('http://www.w3.org/2000/svg', name);
  for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
  return node;
};
const sign = { good: '✓', bad: '×' };
const symbol = (mark) => (sign[mark?.rating] ?? '') + (mark?.note?.trim() ? ' •' : '');
const choice = (target, mark) => [target.label, symbol(mark)].filter(Boolean).join(' ');

export function mount() {
  const staff = document.getElementById('staff'), scroll = document.getElementById('scroll');
  const layer = svg('svg', { id: 'training-score', 'aria-hidden': 'true', hidden: '' });
  const panel = document.createElement('section');
  panel.id = 'training';
  panel.setAttribute('aria-label', 'Listening notes');
  panel.innerHTML = `
    <div class="tr-line">
      <h2>Listening notes</h2>
      <span id="tr-invitation">Play a bass to rate its measures, transitions and ending.</span>
      <button id="tr-edit" type="button" hidden>Edit bass</button>
      <div id="training-tools"></div>
    </div>
    <div id="tr-review" hidden>
      <div class="tr-line">
        <select id="tr-round" aria-label="Round to review"></select>
        <select id="tr-target" aria-label="Measure, transition or ending"></select>
        <button id="tr-live" type="button" title="Follow the sounding measure">Follow</button>
        <div id="tr-grades" role="group" aria-label="Rate selection">
          <button type="button" data-grade="good">✓ Good</button>
          <button type="button" data-grade="bad">× Bad</button>
          <button type="button" data-grade="">Clear</button>
        </div>
        <label id="tr-comment">Note <input type="text" id="tr-note" maxlength="8192" placeholder="Beat 4, no trill…" autocomplete="off"></label>
      </div>
      <p>Click a measure, barline or ending to cycle through good, bad and clear.
        <span>Faded notes belong to the previous round. Shift-click to add a note.</span> <span><kbd>Y</kbd> / <kbd>N</kbd> rate the playing measure.</span></p>
    </div>`;
  scroll.append(layer);
  scroll.after(panel);

  const el = (id) => panel.querySelector('#tr-' + id);
  const rounds = el('round'), select = el('target'), note = el('note'), follow = el('live');
  const grades = panel.querySelectorAll('[data-grade]');
  let view, groups, current, picked, reviewRound, editing = false;
  let drawn, shown, selection, byId, entries = [], pressed;

  function draw(row) {
    const { image, ink } = view;
    if (drawn?.image === image && drawn.row === row && drawn.ink === ink) return;
    // copy the actual zoom, including changes to the size of the score pane
    for (const key of ['width', 'height', 'viewBox']) layer.setAttribute(key, staff.getAttribute(key));
    const boxes = geometry(image, view.targets, row[0].round, ink);
    const layout = JSON.stringify(boxes.map(b => [b.id, b.x, b.y, b.width, b.height]));
    drawn = { image, row, ink, layout, changed: drawn?.layout !== layout };
    if (!drawn.changed) return;
    // The map paints measures first, so a barline wins on shared edges.
    entries = boxes.map(({ id, kind, x, y, width, height }) => {
      const g = svg('g', { 'data-target': id, 'data-kind': kind });
      const title = svg('title'), rect = svg('rect', { x, y, width, height });
      const center = x + width / 2;
      const line = svg('line', { x1: x + 1, x2: x + width - 1, y1: y + 2, y2: y + 2 });
      const label = svg('text', { x: kind === 'ending' ? x + width - 1 : center, y: y + 20,
        'text-anchor': kind === 'ending' ? 'end' : 'middle' });
      g.append(title, rect, line, label);
      return { g, title, label };
    });
    layer.replaceChildren(...entries.map(e => e.g));
  }

  function render(force = false) {
    const row = groups.get(reviewRound ?? byId?.get(picked)?.round ?? current?.round);
    const active = Boolean(row && !editing);
    document.body.classList.toggle('training-open', active);
    el('invitation').hidden = Boolean(row);
    el('edit').hidden = !row;
    const mode = editing ? 'Rate this take' : 'Edit bass';
    if (el('edit').textContent !== mode) el('edit').textContent = mode;
    el('review').hidden = !active;
    layer.toggleAttribute('hidden', !active || !view.image);
    if (!active) return;
    // Selection in the panel never overrides the ink still on the page.
    if (view.image) draw(view.ink.length && current ? groups.get(current.round) : row);
    if (!force && shown === row && !drawn?.changed) return;
    if (shown !== row) {
      select.replaceChildren(...row.map(t => new Option(t.label, t.id)));
      rounds.value = row[0].round;
      shown = row;
    }
    const target = byId.get(picked) ?? (current.round === row[0].round ? current : row[0]);
    selection = target;
    select.value = target.id;
    follow.setAttribute('aria-pressed', String(reviewRound == null && picked == null));
    follow.textContent = target.round !== current.round ? 'Follow ' + current.round : 'Follow';
    const mark = view.marks[target.id];
    for (const button of grades) {
      if (!button.dataset.grade) button.disabled = !mark?.rating;
      else button.setAttribute('aria-pressed', String(button.dataset.grade === mark?.rating));
    }
    if (note.value !== (mark?.note ?? '')) note.value = mark?.note ?? '';
    note.setAttribute('aria-label', 'Note for round ' + target.round + ', ' + target.label);
    for (const [i, t] of row.entries()) {
      const text = choice(t, view.marks[t.id]);
      if (select.options[i].text !== text) select.options[i].text = text;
    }
    for (const { g, title, label } of entries) {
      const { target: id, kind } = g.dataset, info = view.marks[id];
      const t = byId.get(id);
      if (!t) continue;
      g.dataset.grade = info?.rating ?? '';
      g.classList.toggle('tr-now', id === current.id && view.playing);
      g.classList.toggle('tr-selected', id === target.id);
      label.textContent = (kind === 'ending' ? 'End ' : '') + symbol(info);
      title.textContent = 'Round ' + t.round + ' · ' + choice(t, info) + (info?.note ? ' — ' + info.note : '');
    }
    if (drawn) drawn.changed = false;
  }

  function save(target, patch) {
    if (!target || el('review').hidden) return;
    view.save(target, { rating: null, note: '', ...view.marks[target.id], ...patch });
    render(true);
  }

  // The score follows the player across repeats. An explicit round choice
  // or a note in progress keeps the intended round, even on the last beat.
  function pin() {
    if (!selection || el('review').hidden) return;
    reviewRound = selection.round;
    picked = selection.id;
    render(true);
  }
  el('edit').onclick = () => { editing = !editing; render(true); };
  follow.onclick = () => { reviewRound = picked = null; view.review(current.round); render(true); };
  rounds.onchange = () => { reviewRound = Number(rounds.value); picked = null; view.review(reviewRound); render(true); };
  select.onchange = () => { picked = select.value; reviewRound = Number(rounds.value); render(true); };
  for (const button of grades) button.onclick = () => save(selection, { rating: button.dataset.grade || null });
  note.onfocus = pin;
  note.oninput = () => save(selection, { note: note.value });
  note.onkeydown = e => { if (!e.isComposing && ['Enter', 'Escape'].includes(e.key)) note.blur(); };
  panel.addEventListener('keydown', e => {
    if (e.target.matches('input, select, textarea, [contenteditable]')) e.stopPropagation();
  });
  // A redraw between press and release must never move a vote to fresh ink.
  layer.addEventListener('pointerdown', e => {
    const id = e.target.closest('[data-target]')?.dataset.target;
    pressed = id && {id, pointer:e.pointerId};
  });
  layer.addEventListener('pointercancel', () => { pressed = null; });
  layer.addEventListener('click', e => {
    if (layer.hasAttribute('hidden') || el('review').hidden) return;
    const id = pressed && e.pointerId === pressed.pointer ? pressed.id : e.target.closest('[data-target]')?.dataset.target;
    pressed = null;
    const target = byId?.get(id);
    if (!target) return;
    reviewRound = null;
    picked = id;
    if (e.shiftKey) { render(true); note.focus({ preventScroll: true }); return; }
    const rating = view.marks[id]?.rating;
    save(target, { rating: rating === 'good' ? 'bad' : rating === 'bad' ? null : 'good' });
  });
  document.addEventListener('keydown', e => {
    if (!current || el('review').hidden || !view.playing || e.repeat || e.defaultPrevented || e.isComposing ||
        e.ctrlKey || e.metaKey || e.altKey || !/^[yn]$/i.test(e.key) ||
        e.target.closest('input, select, textarea, [contenteditable]') || document.querySelector(':popover-open')) return;
    e.preventDefault();
    reviewRound = picked = null;
    save(current, { rating: e.key.toLowerCase() === 'y' ? 'good' : 'bad' });
  });

  return { update(next) {
    const reset = !view || view.runId !== next.runId;
    const regroup = reset || view.targets !== next.targets;
    const changed = regroup || view.ink !== next.ink || view.marks !== next.marks || view.playing !== next.playing;
    view = next;
    if (reset) {
      pressed = picked = reviewRound = current = selection = shown = byId = drawn = null;
      layer.replaceChildren();
      entries = [];
      editing = false;
      note.blur();
      note.value = '';
      select.replaceChildren();
    }
    if (regroup) {
      byId = new Map(view.targets.map(t => [t.id, t]));
      groups = Map.groupBy(view.targets, t => t.round);
      rounds.replaceChildren(...Array.from(groups.keys(), n => new Option('Round ' + n, n)));
      if (!groups.has(reviewRound)) reviewRound = null;
    }
    const row = groups.get(view.round) ?? Array.from(groups.values()).at(-1);
    const live = row?.findLast(t => t.kind === 'measure' && t.start <= view.time) ?? row?.[0];
    if (!changed && live === current && (!live || view.image === drawn?.image)) return;
    if (live?.round !== current?.round && reviewRound == null) picked = null;
    const moved = live !== current;
    current = live;
    render(changed || moved);
  } };
}
