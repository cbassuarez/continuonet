"""Apply after dev/training/launch.install, before the final session hash."""
from pathlib import Path

def install(files, edit):
    files['training/notes.mjs'] = Path(__file__).with_name('notes.mjs').read_bytes()

    def change(name, old, new):
        edit(files, 'plain/' + name + '.js', old, new)

    # Keep the same system under the pointer during a line or page change.
    change('script', 'else if (follow) {',
           "else if (follow && !document.body.classList.contains('tr-drawing')) {")
    # Capture the exact originating row before the strike cursor advances.
    # placed() carries enumerable mark fields to the upper renderer.
    change('take', 'written[i].push({ m, on: place(on, k)',
           'written[i].push({ m, contact: notes[from.note - 1], on: place(on, k)')
    change('staff', 'past, m }) => {', 'past, m, scheduleHit }) => {')
    change('staff', '    let out = glyph(head, x, top, size);', '''    const headOnly = glyph(head, x, top, size);
    let out = scheduleHit ? `<g data-part="upper" data-note-index="${scheduleHit.index}" data-round="${scheduleHit.round}">${headOnly}</g>` : headOnly;''')
    # Every tied part, including data-more groups on following systems, gets
    # its own head-sized hit region. All parts refer to the original attack.
    change('staff', '          group += glyph(head, x, top);',
           '          group += `<g data-part="bass" data-bass-column="${part.i}">${glyph(head, x, top)}</g>`;')
    edit(files, 'training/session.mjs', '    inscribed(written) {',
         '    noteRun() { return active?.run; },\n    inscribed(written) {')
    change('script', 'function inscribe() { trainer.inscribed(written);',
           '''import { tagBass, tagUpper } from './training/notes.mjs';
function tagWrittenBass() {
  const run = trainer.noteRun();
  tagBass(staff, written, run, i => {
    const n = run.piece.notes[i];
    return n && !n.rest ? midiOf(n, signature(run.piece.key)) : null;
  });
}
function inscribe() {
  tagUpper(written, trainer.noteRun());
  tagWrittenBass();
  trainer.inscribed(written);''')
    # The score can redraw without the geometry moving (e.g. bass highlight).
    change('script', 'if (draw.shown !== image.svg) { draw.shown = staff.innerHTML = image.svg; glide(columns); }',
           'if (draw.shown !== image.svg) { draw.shown = staff.innerHTML = image.svg; glide(columns); tagWrittenBass(); }')
    change('script', "function erase() { written = []; $('keys-struck').innerHTML = ''; }",
           "function erase() { written = []; $('keys-struck').innerHTML = ''; tagWrittenBass(); }")
    change('script', "  written = [];\n  $('keys-struck').innerHTML = '';",
           "  written = [];\n  $('keys-struck').innerHTML = '';\n  tagWrittenBass();")
