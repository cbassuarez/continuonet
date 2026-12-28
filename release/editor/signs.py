"""Engrave a pair of repeat signs around each written passage on both staves."""


def install(files, edit):
    def patch(before, after):
        edit(files, 'staff.js', before, after)

    patch("import G from './glyphs.js';", """import { sections } from './repeats.js';
import G from './glyphs.js';""")
    patch('if (repeats(piece)) { out += thick(x)', 'if (outerSigns(piece)) { out += thick(x)')
    patch('// The music as a row of parts,', """// The whole-piece pass control stays independent of written repeats.
const outerSigns = (piece) => repeats(piece) && !sections(piece).length;
// Place the heavy stroke at the same horizontal position on both staves. At
// a shared boundary the second sign borrows it from the first, unless wrapped.
function repeatSign({ x, start, joined, boundary }, upper = false) {
  const at = x / SPACE / (upper ? SMALL : 1), top = upper ? HAND : TOP;
  const thin = start ? at + 0.9 : at - 0.5, dots = start ? at + 1.4 : at - 1.3;
  let ink = joined ? '' : rect(at, top, 0.5, 4);
  ink += old ? rect(thin, top - 0.12, 0.1, 4.24) : rect(thin, top, 0.16, 4);
  ink += glyph('dot', dots, top + 1.5) + glyph('dot', dots, top + 2.5);
  return `<g data-${upper ? 'hand' : ''}repeat="${start ? 'start' : 'end'}" data-boundary="${boundary}">${ink}</g>`;
}

// The music as a row of parts,""")
    patch("const final = piece.finish && repeats(piece) && last > 0 ? last : -1, all = [];", """const ranges = sections(piece), starts = new Set(ranges.map((s) => s.from)), stops = new Set(ranges.map((s) => s.to));
  const final = piece.finish && (repeats(piece) || upbeat(piece)) && last > 0 ? last : -1, all = [];""")
    patch("if (i === final) { all.push({ kind: 'final', i, wide: 2.4 }); t = upbeat(piece); accidentals = new Map(); }", """if (i === final) {
      if (!stops.has(i - 1)) all.push({ kind: 'final', i, wide: 2.4 });
      t = upbeat(piece); accidentals.clear();
    }
    if (starts.has(i)) { all.push({ kind: 'forward', i, wide: 2.9 }); accidentals.clear(); }""")
    patch('const ends = left <= 1e-9 && (i === last || i === final - 1);',
          'const ends = left <= 1e-9 && (i === last || i === final - 1 || stops.has(i) || starts.has(i + 1));')
    patch("""  });
  all.push({ kind: 'end', i: last, wide: 1.5 });""", """    if (stops.has(i)) {
      all.push({ kind: 'back', i, wide: starts.has(i + 1) || i === last ? 1.9 : 2.8 });
      accidentals.clear();
    }
  });
  if (!stops.has(last)) all.push({ kind: 'end', i: last, wide: 1.5 });""")
    patch("if (b < count - 1 && all[b + 1].kind !== 'note' &&", """// A closing sign travels with its last note, an opening with its first.
    if (all[b].kind === 'forward') continue;
    if (b < count - 1 && all[b + 1].kind !== 'forward' && all[b + 1].kind !== 'note' &&""")
    patch('repeated = repeats(piece), sig =', 'repeated = outerSigns(piece), sig =')
    patch('const barlines = [], close =', 'const turns = [], barlines = [], close =')
    patch("if (part.kind === 'final') { close(); body += colon(x - 0.6) + bars(x + 0.2)", """if (part.kind === 'forward' || part.kind === 'back') {
        close();
        const start = part.kind === 'forward', joined = start && part !== parts[0] && turns.at(-1)?.boundary === part.i;
        const turn = { start, joined, boundary: start ? part.i : part.i + 1, x: joined ? turns.at(-1).x : n(x + (start ? 0 : 1.3)) };
        turns.push(turn); body += repeatSign(turn); x += part.wide;
      }
      else if (part.kind === 'final') { close(); body += (repeated ? colon(x - 0.6) : '') + bars(x + 0.2)""")
    patch("if (piece.notes.length && end) {", """if (!end && parts.at(-1)?.kind === 'note' && all[b + 1].kind === 'forward') {
      body += bars(x); barlines.push(n(x));
    }
    if (piece.notes.length && end && done !== null) {""")
    patch("} else if (piece.notes.length && old) {", "} else if (piece.notes.length && !end && old) {")
    patch('lines.push({ barlines, meterAt:', 'lines.push({ turns, barlines, meterAt:')
    patch('lines.map(({ barlines, meterAt, end, spare }', 'lines.map(({ turns, barlines, meterAt, end, spare }')
    patch('for (const px of barlines) out +=', """for (const turn of turns) out += repeatSign(turn, true);
    for (const px of barlines) out +=""")
