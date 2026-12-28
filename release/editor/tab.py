"""Keep ink and sound on the performance clock across delayed browser frames."""


def install(files, edit):
    # Install after the sealed keyboard's case response and before asset versioning.
    for prefix in ('', 'plain/'):
        if prefix and prefix + 'take.js' not in files:
            continue
        take, script, audio = (prefix + name + '.js' for name in ('take', 'script', 'audio'))
        edit(files, take, """  while (from.bass + 1 < bass.length && bass[from.bass + 1][0] <= now + 0.02) {
    from.bass += 1;
    const [, i] = bass[from.bass];
    if (i === 0) written.forEach((column) => column?.forEach((mark) => { mark.past = true; }));
    written[i] = [];
    changed = true;
  }""", """  // A single frame can span several bass changes or even a repeat. Merge by onset.
  const advance = (time) => {
    while (from.bass + 1 < bass.length && bass[from.bass + 1][0] <= time + 0.02) {
      from.bass += 1;
      const [, i] = bass[from.bass], previous = bass[from.bass - 1]?.[1];
      if (i <= previous) {
        for (let j = i; j <= previous; j++) written[j]?.forEach((mark) => { mark.past = true; });
      }
      written[i] = [];
      changed = true;
    }
  };""")
        loop = '  while (from.note < notes.length && notes[from.note][1] <= now) {'
        edit(files, take, loop, loop + '\n    advance(notes[from.note][1]);')
        edit(files, take, '  return changed;', '  advance(now);\n  return changed;')
        edit(files, take, '  for (const [t] of bass.slice(1)) strike(written, from, { ...take, notes, bass, now: t - 0.021 }, piece);\n', '')
        # The timer may finish the take while animation frames are still suspended.
        start = '  step();\n}\nfunction erase()'
        edit(files, script, start, '  mine.finishWriting = () => { if (performance === mine) struck(from); };\n' + start)
        edit(files, audio, '    } else if (now > this.length + 1.6) this.stop();', """    } else if (now > this.length + 1.6) {
      this.finishWriting?.();
      this.stop();
    }""")
        attack = '      const [m, on, off, octave] = this.notes[this.next++];'
        edit(files, audio, attack, attack + """
      // Past starts fire immediately in Web Audio. Keep later attacks on the original clock.
      if (on < now) continue;""")
