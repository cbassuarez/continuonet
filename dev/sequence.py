"""Pass verified hand history through the existing worker."""
from textwrap import indent


def bridge(source):
    # The site applies explicit rests and bare bass after realization. Supply
    # that exact projection to the reader as well for the continued hand check.
    src = source.decode()
    a = src.index('    sec = record.clock(p)[1]')
    b = src.index('    return json.dumps(dict(\n        seed=', a)
    project = '    def schedule(p):\n' + indent(src[a:b], '    ') + '        return bass, length, notes\n'
    src = src[:a] + '    bass, length, notes = schedule(p)\n' + src[b:]
    def edit(old,new):
        nonlocal src
        if src.count(old) != 1:
            raise ValueError('Unrecognized bridge')
        src = src.replace(old,new)
    start = "    for attempt in range(c.pop('tries', 1)):"
    edit(start,project + start)
    # The shared reader already assigns omissions, including the optional
    # figures. Keep the amount itself so every hand sees the same request.
    edit(src[src.index('def thin('):src.index('def bare(')], '')
    edit("""hand = {'school': school}
            if florid < 1 or light:
                hand['omit'] = thin(c, florid, light)
            p = reader.chains(**c, rh_options=hand)""",
        """project = (lambda trial: schedule(trial)[2]) if 'continuation' in c and (hands or silent) else None
            p = reader.chains(**c, school=school, florid=florid, light=sorted(light), projection=project)""")
    edit("seed=c['seed'], length=length, bass=bass, notes=notes,", """seed=c['seed'], length=length, bass=bass, notes=notes,
        **({'join29': p['round024']['join29']} if 'join29' in p['round024'] else {}),""")
    compile(src,'bridge.py','exec')
    return src.encode()


def transport(files,edit):
    files['bridge.py'] = bridge(files['bridge.py'])
    def change(old,new):
        edit(files,'script.js',old,new)
    def block(start,stop,new):
        s=files['script.js'].decode()
        a=s.index(start)
        change(s[a:s.index(stop,a)],new)

    # A short counted score may still be one complete solve. Otherwise create
    # the next request only from the actual winning predecessor, with an
    # explicit cut and two notes of context. No unverified emergency replay.
    block('// A long piece is worked out','function stretch(','''// Keep the native audio clock and include any verified rest before all incoming events.
function appendReading(mine, reading, options) {
  const hand = reading.join29;
  if (hand) {
    const { last, count, rounds } = options;
    if (hand.before !== (mine.history?.digest ?? null) || last !== hand.after.body.closed ||
        hand.keep !== (last ? null : count * rounds) ||
        !Number.isInteger(hand.pause_ms) || hand.pause_ms < 0 || hand.pause_ms > 80)
      throw new Error('Out-of-order performance');
    if (mine.history && mine.length < mine.now + 0.12) {
      mine.closed = true;
      say('The next round was late. Press Play to try again.');
      return;
    }
    mine.history = hand.after;
    const d = hand.pause_ms / 1000;
    if (d) reading = { ...reading, length: reading.length + d, bass: reading.bass.map(t => t + d),
      notes: reading.notes.map(([m,a,b,u]) => [m,a+d,b+d,u]) };
  } else if (mine.history || !options.last) throw new Error('Missing hand history');
  mine.add(reading, options);
}
''')
    change('left = piece.passes || Infinity, opening = false','left = piece.passes || Infinity, opening = false, after = null')
    change('  const rounds = Math.min(left,', '''  if (length !== Infinity) length = 4;
  const rounds = Math.min(left,''')
    change('lead = opening && !last;', 'lead = !last;')
    change('config: configuration({ seed: fresh(), passes: last || lead ? rounds : rounds + 1, lead })',
           '''config: { ...configuration({ seed: fresh(), passes: rounds, lead }),
        ...(!last || after ? { continuation: { after, keep: last ? null : body() * rounds } } : {}) }''')
    block('    if (!first.last) later = stretch','    const result = await first.result;', '')
    change('    const board = keyboard(), count = body();', '''    if (!first.last) later = stretch(12, { left, after: result.join29.after });
    const board = keyboard(), count = body();''')
    block('    const join = (reading,','    performance = new Performance(board,', '''    const join = (reading, { rounds, last }) => appendReading(performance, reading, { count, rounds, last });
    let asked = false;
    round = 1;
    const more = async () => {
      // add() immediately calls tick(). Disable its repeat shortcut before
      // returning, even if there is already a worker job in flight.
      performance.again = null;
      // A worker can disappear without ever resolving. Never wait in
      // silence beyond the last committed key or invent a repeated hand.
      if (!performance.closed && performance.now >= performance.length) {
        performance.closed = true;
        later?.cancel();
        later = null;
        if (performance.finishJob) drop(performance.finishJob);
        ending = '';
        say('The next round was late. Press Play to try again.');
        return;
      }
      if (asked || ending || performance.closed) return;
      asked = true;
      const mine = performance;
      const active = () => turn === turns && mine === performance && !mine.closed && !ending;
      try {
        const next = later ??= stretch(12, { left, after: mine.history });
        const reading = await next.result;
        if (later === next) later = null;
        if (!active()) return;
        if (reading.error) {
          if (++tries > 2) {
            mine.closed = true;
            say('The player could not continue. Press Play to try again.');
          }
          return;
        }
        await load(reading);
        // Keep just the imminent round committed for an open performance.
        while (active() && !piece.passes && mine.length - mine.now > 2.7)
          await new Promise(resolve => setTimeout(resolve, 90));
        if (!active()) return;
        tries = 0;
        left -= next.rounds;
        join(reading, next);
      } catch (error) {
        if (active()) {
          mine.closed = true;
          say('The player could not continue. Press Play to try again.');
          console.warn(error);
        }
      } finally { asked = false; }
    };
''')
    change('const result = await ask({ kind: \'realize\', config: configuration({ seed: fresh(), passes: 1 }) }, { first: true });',
           """mine.finishJob = request({ kind: 'realize', config: { ...configuration({ seed: fresh(), passes: 1 }),
      continuation: { after: mine.history, keep: null } } }, { first: true });
    const result = await mine.finishJob.result;
    mine.finishJob = null;
    if (mine.closed || performance !== mine) return;""")
    change('const playing = performance;', """const playing = performance;
  if (playing?.finishJob) drop(playing.finishJob);""")
    change('// A slow computer has the rest of a counted piece ready before it begins. An open-ended one can go round again while it waits.',
           '// Give a slow counted continuation a head start without blocking playback indefinitely.')
    change('await later.result;', 'await Promise.race([later.result, new Promise(done => setTimeout(done, 6000))]);')
    change('if (turn === turns) mine.end(result, count);',
           'if (turn === turns && performance === mine && !mine.closed) appendReading(mine, result, { count, rounds: 1, last: true });')
    change('if (!performance || ending) return;','if (!performance || ending || performance.closed) return;')
    change("  ending = '';\n  transport();\n}\nasync function toggle()", """  if (performance === mine) {
    mine.closed = true;
    ending = '';
    say('The player could not finish this round. Press Play to try again.');
    transport();
  }
}
async function toggle()""")
