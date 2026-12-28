"""Keep a written pickup across sectional calls to the R115 reader."""


def install(files, edit):
    def change(before, after):
        edit(files, 'bridge.py', before, after)

    change('def _terminal_identity(c, words):', '''
def _pickup_sections(c, path, words):
    # A strain cut can be inside a bar. The reader recognizes an anacrusis
    # from the first written downbeat and its complementary last measure.
    meter = c['meter']
    if isinstance(meter, str):
        n, d = map(int, meter.split('/'))
        require(n > 0 and d > 0, 'Invalid time signature')
        meter = 4 * n / d
    full = figures.read(c['text'], c['key'], meter)
    phase = full['slots'][0].beat
    if not phase:
        return 0, {}

    # Retain the real downbeats in each strain. Never pass a repeat
    # boundary as a barline or count a barline as a preview attack.
    boundaries = set()
    index = 0
    for token in c['text'].replace('|', ' | ').split():
        if token == '|':
            boundaries.add(index)
        else:
            index += 1
    texts = {}
    for _, a, b in path:
        if a in texts:
            continue
        text = ' '.join(('| ' if i in boundaries else '') + words[i] for i in range(a, b))
        section = figures.read(text, c['key'], meter)
        require(section['slots'][0].beat == phase, 'Strain loses the pickup')
        texts[a] = text
    return phase, texts


def _terminal_identity(c, words, text=None):''')
    change("decisions.written(' '.join(words), c['key'], bar, None, 1, None)",
           "decisions.written(text or ' '.join(words), c['key'], bar, None, 1, None)")
    change("    archive = {}\n    if after:", """    phase, sections = _pickup_sections(c, path, words)
    archive = {}
    if after:""")
    change("        part = _part(c, words, slots, start, stop, more)", """        part = _part(c, words, slots, start, stop, more)
        if phase:
            part['text'] = sections[start]""")
    change("terminal = _terminal_identity(c, words[a:b]) if final else None",
           "terminal = _terminal_identity(c, words[a:b], sections.get(a)) if final else None")
    change("        issued = len(notes)", """        if phase:
            trace[-1]['phase'] = phase
        issued = len(notes)""")
    compile(files['bridge.py'], 'bridge.py', 'exec')
