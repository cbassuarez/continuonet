"""A read-only, scrollable score during phone playback, including saved takes."""


def install(files, edit):
    def script(before, after):
        edit(files, 'script.js', before, after)

    edit(files, 'index.html', '<div id="transport" inert>', '''<div id="transport" inert>
    <button type="button" id="follow" aria-controls="scroll" aria-label="Follow music" hidden>Follow</button>''')
    edit(files, 'index.html', '  </style>', '''    /* During a performance, give the editor's space to the music. */
    body.listening { height: 100dvh; min-height: 0; overflow: hidden; }
    .listening :is(#choose, #setting, #back, #note, footer) { display: none; }
    .listening #top { grid-template: 'title title' 44px 'play beside' 48px 'status status' auto / auto 1fr; column-gap: 12px; }
    .listening #follow { grid-area: 1 / 1 / 2 / -1; place-self: start end; color: var(--pen); text-decoration: underline; text-underline-offset: 3px; }
    .listening #beside { margin: 0; place-self: center end; }
    .listening #during { gap: 16px; }
    .listening #status { grid-area: status; margin: 8px 0 0; height: auto; line-height: 20px; white-space: normal; }
    .listening #scroll { flex: 1 1 0; min-height: 0; margin-top: 4px; touch-action: pan-y pinch-zoom; overscroll-behavior-y: contain; user-select: none; -webkit-user-select: none; }
    .listening #staff { pointer-events: none; }
    /* Keep the editor selection, including its underline, out of every playback view. */
    #staff.playing :is([data-selected], [data-selected] + rect) { display: none; }
    @media (max-width: 479px) {
      .listening #top { grid-template-columns: 1fr auto; }
      .listening #top:has(#last:not([hidden])) .piper { display: none; }
    }
    @media (max-width: 359px) {
      .listening #play .w { width: 92px; padding-left: 8px; font-size: 21px; }
      .listening #during, .listening #during .w { gap: 6px; }
      .listening .piper { display: none; }
    }
    @media (min-width: 616px) and (max-height: 540px) {
      .listening #top { grid-template: 'title play beside follow' 48px 'status status status status' auto / auto auto auto 1fr; column-gap: 18px; }
      .listening #follow { grid-area: follow; }
      .listening :is(h1, #follow) { align-self: center; padding: 0; }
      .listening .piper { display: none; }
      .listening #status { margin-top: 4px; }
    }
    @media (prefers-reduced-motion: no-preference) {
      .listening :is(#note, footer) { opacity: 0; translate: 0 12px; pointer-events: none;
        transition: opacity .16s ease-out, translate .16s ease-in, display .16s allow-discrete; }
    }
  </style>''')

    script('// ---- drawing ----', '''// A touch on the score belongs to the browser until Stop or the end of the take.
const handset = matchMedia('(max-width: 760px), (pointer: coarse) and (max-width: 999px) and (max-height: 540px)');
const followMusic = $('follow');
let listening = false;
function listen() {
  const active = handset.matches && Boolean(performance || busy);
  if (active === listening) return;
  listening = active;
  press = ghost = null;
  followMusic.hidden = true;
  if (active) {
    for (const sheet of document.querySelectorAll(':popover-open')) sheet.hidePopover();
    if (![$('play'), $('stop'), $('last')].includes(document.activeElement)) $('play').focus({ preventScroll: true });
  }
  box.inert = document.querySelector('footer').inert = active;
  staff.setAttribute('tabindex', active ? '-1' : '0');
  staff.setAttribute('role', active ? 'img' : 'application');
  if (active) {
    staff.removeAttribute('aria-describedby');
    scroll.setAttribute('tabindex', '0');
    scroll.setAttribute('role', 'region');
    scroll.setAttribute('aria-label', 'Score');
  } else {
    staff.setAttribute('aria-describedby', 'keys');
    for (const name of ['tabindex', 'role', 'aria-label']) scroll.removeAttribute(name);
  }
  document.body.classList.toggle('listening', active);
  if (!active) requestAnimationFrame(() => { if (!listening) draw({ follow: true }); });
}
handset.addEventListener('change', listen);
function listeningStatus() {
  if (context.state !== 'running') return 'Paused.';
  if (replaying) return replaying === sent ? 'Playing the shared take.' : 'Replaying this take.';
  if (piece.passes === 1 && !sections(piece).length && !whole?.form) return 'Playing.';
  return playing();
}
// A swipe detaches the score. Do not steal it back on the next bass attack.
function browse() {
  if (listening && scroll.scrollHeight > scroll.clientHeight + 1) followMusic.hidden = false;
}
for (const event of ['touchmove', 'wheel']) scroll.addEventListener(event, browse, { passive: true });
followMusic.addEventListener('click', () => {
  followMusic.hidden = true;
  $('play').focus({ preventScroll: true });
  draw({ follow: true });
});

// ---- drawing ----''')
    script('else if (follow) {', 'else if (follow && followMusic.hidden) {')
    script('new ResizeObserver(() => draw()).observe(scroll);',
           'new ResizeObserver(() => draw({ follow: listening && sounding >= 0 })).observe(scroll);')
    script('  const at = e.target;\n  if ((e.metaKey', '''  const at = e.target;
  if (listening && e.key !== 'Escape' && e.key !== ' ') {
    if (/^(ArrowUp|ArrowDown|PageUp|PageDown|Home|End)$/.test(e.key)) browse();
    return;
  }
  if ((e.metaKey''')
    for event in ('pointerdown', 'pointermove', 'pointerup'):
        start = f"staff.addEventListener('{event}', (e) => {{"
        script(start, start + '\n  if (listening) return;')
    script("  $('during').hidden = !during;",
           "  $('during').hidden = !during;\n  staff.classList.toggle('playing', during);")
    script('function transport() {', 'function transport() {\n  listen();')
    script('  status.value = news || (performance ?',
           '  status.value = news || (listening && performance ? listeningStatus() : performance ?')
