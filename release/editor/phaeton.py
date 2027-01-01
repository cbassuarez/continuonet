"""Edit the public Phaéton excerpt without rewriting the R183 evaluation inputs."""


def install(files, edit):
    # The first beat of bar 9 closes this excerpt. It belongs to every
    # traversal, complementing the initial two quarters across a repeat.
    edit(files, 'presets.js',
         """    { name: 'Lully, Chaconne from Phaéton', by: `Paris, 1683. ${LULLY}.`, k: 'G', m: '3/4', g: 'chaconne', r: 'french', b: 'G2*1 G3*2 | D3*2 D3*1 | E3:5-6*2 C3*1 | D3:7*1 D2:7*2 | G2*1 G3*2 | D3*2 D3*1 | E3:5-6*2 C3*1 | D3:64*1 D2*2', f: 'G2*3',
      sourceUrl: PHAETON, sourceLabel: 'Phaéton, edited by Nicolas Sceaux.' },""",
         """    { name: 'Lully, Chaconne from Phaéton (excerpt)', by: 'Paris, 1683. Eight-bar opening from the pickup through beat one of bar 9. Ed. Nicolas Sceaux.',
      k: 'G', m: '3/4', g: 'chaconne', r: 'french',
      b: 'G3*1 G3*1 | D3*2 D3*1 | E3:[]-6*2 C3*1 | D3:7*1 D2*2 | G2*1 G3*2 | D3*2 D3*1 | E3:[]-6*2 C3*1 | D3:64*1 D2*2 | G2*1',
      sourceUrl: PHAETON, sourceLabel: 'Phaéton, Act II, scene V, no. 2-8. Opening ground from Nicolas Sceaux’s edition.' },""")
    edit(files, 'source.js',
         "['Lully, Chaconne from Phaéton', 'Lully, Phaéton. Edition by Nicolas Sceaux.']",
         "['Lully, Chaconne from Phaéton (excerpt)', 'Phaéton, eight-bar opening. Ed. N. Sceaux.']")
    edit(files, 'index.html', 'Phaéton supplies the Chaconne and the opening strains',
         'The Chaconne excerpt runs from the pickup to the first beat of bar 9. Phaéton also supplies the opening strains')

    # In written figures '_' carries the previous harmony and '-6' lowers
    # a sixth. An empty first space starts a fresh, unfigured harmony.
    edit(files, 'figures.js', '  let items = [], run = [], aside = null, slashed = false;',
         """  // [] before a change leaves the first subdivision unfigured.
  if (text.startsWith('[]-')) {
    tokens.splice(0, 3);
    if (!tokens.length) fail('missing change after blank');
    parts.push({ blank: true, items: [] });
  }
  let items = [], run = [], aside = null, slashed = false;""")
    edit(files, 'figures.js', '    if (part.hold) continue;', '    if (part.blank || part.hold) continue;')
    edit(files, 'figures.js', '        if (part.mode) { now = silent(part.mode);',
         """        if (part.blank) now = plain();
        else if (part.mode) { now = silent(part.mode);""")
    edit(files, 'staff.js', 'if (i) out += rect(at - hang -', 'if (i && !all[i - 1].blank) out += rect(at - hang -')
    edit(files, 'staff.js', 'if (k && ![part, parts[k - 1]].some((p) => p.hold',
         'if (k && ![part, parts[k - 1]].some((p) => p.blank || p.hold')
    edit(files, 'index.html', '      <tr><td nowrap>_</td>',
         """      <tr><td nowrap>[]-6</td><td>Start with the plain chord. The 6 enters halfway through the held bass note.</td></tr>
      <tr><td nowrap>_</td>""")
