"""Preserve written barlines in the local score round trip. No new controls."""


def notation(files, edit):
    def change(before, after):
        edit(files, 'music.js', before, after)
    change(r"return text.replace(/\|/g, ' ').split(/\s+/).filter(Boolean).map((word) => {",
           r"const notes = text.replace(/\|/g, ' ').split(/\s+/).filter(Boolean).map((word) => {")
    change("""    return note;
  });
}""", r"""    return note;
  });
  // Keep boundaries with the preceding note so duration edits re-evaluate them.
  let at = 0;
  if (!text.trimStart().startsWith('|')) for (const bar of text.split('|').slice(0, -1)) {
    at += bar.split(/\s+/).filter(Boolean).length;
    if (at && at < notes.length) notes[at - 1].barAfter = true;
  }
  return notes;
}""")
    change("export function write(piece) {", """export function upbeat(piece) {
  const bar = barLength(piece.meter);
  const body = piece.finish && piece.notes.length > 1 ? piece.notes.slice(0, -1) : piece.notes;
  let time = 0, head = 0;
  for (const n of body) {
    time += n.dur;
    if (!n.barAfter) continue;
    if (!head) head = time;
    if (head >= bar || (time - head) % bar) return 0;
  }
  return head && time >= 2 * bar && !(time % bar) ? bar - head : 0;
}

export function write(piece, start = upbeat(piece)) {""")
    change("const final = piece.finish && repeats(piece) && piece.notes.length > 1;",
           "const final = piece.finish && (start || repeats(piece)) && piece.notes.length > 1;")
    change("let t = 0, text = '';", "let t = start, text = '';")
    change("...write({ ...piece, notes }),", "...write({ ...piece, notes }, upbeat(piece)),")
    for name in ('staff.js', 'character.js'):
        edit(files, name, 'alterOf, barLength,', 'alterOf, barLength, upbeat,')
    edit(files, 'staff.js', 'let t = 0, accidentals', 'let t = upbeat(piece), accidentals')
    edit(files, 'staff.js', 't = 0; accidentals = new Map();', 't = upbeat(piece); accidentals = new Map();')
    edit(files, 'character.js', 'let t = 0;\n  let first =', 'let t = upbeat(piece);\n  let first =')
