"""Written repeats, playback clock and mobile listening for the staged editor."""
from pathlib import Path
from . import listening, phaeton, signs, tab

HERE = Path(__file__).resolve().parent


def install(files, edit):
    tab.install(files, edit)
    signs.install(files, edit)
    for name in ('repeats.js', 'repeat_menu.js'):
        files[name] = (HERE / name).read_bytes()

    def patch(before, after):
        edit(files, 'script.js', before, after)

    def all_sites(before, after, count):
        original = files['script.js'].decode()
        if original.count(before) != count:
            raise ValueError(f'Changed editor at {before!r}')
        files['script.js'] = original.replace(before, after).encode()

    edit(files, 'address.js', '// The piece, kept in the address.', """// The piece, kept in the address.
import { decode, encode, sections } from './repeats.js';""")
    edit(files, 'address.js', '  return {\n    key, meter:', '  const piece = {\n    key, meter:')
    edit(files, 'address.js', '  };\n}\nexport function address', """  };
  if (params.has('z')) piece.sections = decode(piece, params.get('z'));
  return piece;
}
export function address""")
    edit(files, 'address.js', "  if (finish) params.set('f', finish);", """  if (finish) params.set('f', finish);
  if (sections(piece).length) params.set('z', encode(piece.sections));""")
    edit(files, 'take.js', 'export const body = (piece) => piece.notes.length',
         """import { expand, project } from './repeats.js';
export const body = (piece) => expand(piece).notes.length""")
    before = 'export function strike(written, from, { notes, bass, length, now }, piece) {'
    edit(files, 'take.js', before, before + '\n  bass = project(bass, piece, from);')

    patch("import { PRESETS } from './presets.js';", """import { PRESETS } from './presets.js';
import { compact, credited, encode, expand, passage, route, sections, spliceNotes } from './repeats.js';
import { editRepeats } from './repeat_menu.js';""")
    patch("'organ_return.py', 'form.js'", "'organ_return.py', 'repeats.js', 'repeat_menu.js', 'form.js'")
    patch('const { text, finish, silent, hands, light } = forPlayer(of)',
          'of = expand(of);\n  const { text, finish, silent, hands, light } = forPlayer(of)')
    patch('const { text, finish } = forPlayer(piece);',
          'const map = route(piece), { text, finish } = forPlayer(expand(piece));')
    patch('(ok ? [] : [i])', '(ok ? [] : [map?.[i] ?? i])')
    patch("const box = $('note'), PIECES = Object.values(PRESETS).flat();",
          """const box = $('note'), originals = Object.values(PRESETS).flat();
const PIECES = [...originals.map(compact), ...originals.filter(p => p.form?.kind === 'binary')];""")
    patch("  if (p.f) params.set('f', p.f);", """  if (p.ranges) params.set('z', encode(p.ranges));
  if (p.f) params.set('f', p.f);""")
    patch('whole = matchPreset(PIECES, piece);', """whole = credited(matchPreset(PIECES, piece), piece);
  $('repeat-menu').disabled = blank;""")
    patch("  $('after').hidden = !repeats(piece)", """  $('after').hidden = sections(piece).at(-1)?.to === piece.notes.length - 1 || !repeats(piece)""")
    patch("  if (!piece.notes.length || piece.notes.at(-1).rest) piece.finish = false;",
          """  if (!piece.notes.length || piece.notes.at(-1).rest) piece.finish = false;
  if (piece.finish && sections(piece).at(-1)?.to === piece.notes.length - 1) piece.finish = false;""")
    patch("piece.notes = []; piece.finish = false;", "piece.notes = []; piece.sections = []; piece.finish = false;")
    patch('piece.notes.shift();', 'spliceNotes(piece, 0, 1);')
    all_sites('piece.notes.splice(', 'spliceNotes(piece, ', 6)
    patch("  if (hear) audition();", """  if ($('repeats').matches(':popover-open')) refreshRepeats();
  if (hear) audition();""")
    patch("unreadable.add(result.note); select(result.note);",
          "const i = route(piece)?.[result.note] ?? result.note; unreadable.add(i); select(i);")
    edit(files, 'source.js', 'link.ariaLabel === label) return;',
         "link.ariaLabel === label && link.getAttribute('aria-description') === preset.by) return;")
    patch("const option = (value, label = value) => new Option(label, value);", """const option = (value, label = value) => new Option(label, value);
function refreshRepeats() {
  editRepeats(piece, whole, selected, () => {
    looking = false;
    changed();
    say('');
  });
}
$('repeats').addEventListener('beforetoggle', e => {
  if (e.newState === 'open') refreshRepeats();
});""")
    patch("const where = atStrain(whole, sounding);", """const where = sections(piece).length || whole?.ranges
    ? passage(piece, whole, performed) : atStrain(whole, sounding);""")
    patch('first && !whole?.form ?', 'first && !whole?.form && !sections(piece).length ?')
    patch('let context, prepared = null', 'let performed = -1;\nlet context, prepared = null')
    all_sites('sounding = i; round = n;', 'performed = i; sounding = route(piece)?.[i] ?? i; round = n;', 2)
    all_sites('characterOf(piece)', 'characterOf(expand(piece))', 2)
    patch('const seconds = () => piece.notes.slice', 'const seconds = () => expand(piece).notes.slice')
    patch('(left - 1) * body() + piece.notes.length', '(left - 1) * body() + expand(piece).notes.length')
    patch('const columns = wide > 680', 'if (wide <= 0) return;\n  const columns = wide > 680')
    # Keep the original controls and fit a single repeat sign beside the round selector.
    edit(files, 'index.html', '<link rel="modulepreload" href="./music.js">', '''<link rel="modulepreload" href="./music.js">
  <link rel="modulepreload" href="./repeats.js">
  <link rel="modulepreload" href="./repeat_menu.js">''')
    page = files['index.html'].decode()
    pos = page.index('</select></span></div>', page.index('<select id="passes"'))
    page = page[:pos] + page[pos:].replace('</select>', """</select><button id="repeat-menu" type="button" class="does" aria-label="Repeat signs" title="Repeat signs" popovertarget="repeats"><span class="w"><svg viewBox="0 0 20 20" aria-hidden="true" fill="currentColor"><path d="M8 0h4v20H8zM5 0h1.4v20H5zm8.6 0H15v20h-1.4z"/><circle cx="2" cy="7" r="1.6"/><circle cx="2" cy="13" r="1.6"/><circle cx="18" cy="7" r="1.6"/><circle cx="18" cy="13" r="1.6"/></svg><span>Repeats</span></span></button>""", 1)
    files['index.html'] = page.encode()
    edit(files, 'index.html', 'aria-label="How many times"', 'aria-label="Whole piece" title="Whole piece"')
    edit(files, 'index.html', '  <section id="manner"', '''  <section id="repeats" class="sheet" popover aria-labelledby="repeat-title">
    <div class="title"><h2 id="repeat-title">Repeat signs</h2><button type="button" class="does" data-icon="clear" popovertarget="repeats" popovertargetaction="hide">Close</button></div>
    <p>Play each marked section twice. The count beside Play applies to the whole piece.</p>
    <div id="repeat-list"></div>
    <div id="repeat-new">
      <label>From <select id="repeat-from" aria-label="First bass note"></select></label>
      <label>through <select id="repeat-to" aria-label="Last bass note"></select></label>
      <button type="button" id="repeat-add" class="does" data-icon="add">Add repeat</button>
    </div>
  </section>
  <section id="manner"''')
    edit(files, 'index.html', '    #setting.away {', """    #repeat-menu { margin-left: 14px; vertical-align: middle; }
    #repeats { inset: min(25vh, 160px) auto auto max(var(--margin), calc(50vw - 218px)); width: min(436px, calc(100vw - 2 * var(--margin))); max-height: 70dvh; overflow: auto; }
    #repeats p { margin: 4px 0 10px; line-height: 1.25; }
    #repeat-list > * { display: flex; align-items: center; gap: 9px; min-height: 38px; }
    #repeat-list input { width: 18px; height: 18px; accent-color: var(--pen); margin: 0; }
    #repeat-list button { color: var(--pen); text-decoration: underline; text-underline-offset: 3px; }
    #repeat-new { display: flex; align-items: center; flex-wrap: wrap; gap: 6px 12px; margin-top: 8px; }
    #repeat-new label { white-space: nowrap; }
    @media (max-width: 999px), (min-width: 1280px) and (max-width: 1859px) {
      #repeat-menu { margin-left: 6px; min-width: 30px; }
      #repeat-menu .w > span { display: none; }
    }
    #setting.away {""")
    edit(files, 'index.html', '@media (max-width: 1519px), (max-height: 859px)',
         '@media (max-width: 1599px), (max-height: 859px)')
    edit(files, 'index.html', '    @media (max-width: 1359px) { #length', """    @media (min-width: 1280px) and (max-width: 1479px) {
      .tray { display: none; }
      #preset { width: 124px; }
    }
    @media (max-width: 1359px) { #length""")

    listening.install(files, edit)
    phaeton.install(files, edit)
