"""Add the preset credit link to both views of the local snapshot."""
from pathlib import Path

HERE = Path(__file__).resolve().parent


def install(files, edit):
    files['source.js'] = (HERE / 'source.js').read_bytes()
    files['source.css'] = (HERE / 'source.css').read_bytes()
    for prefix in ('', 'plain/'):
        if prefix and prefix+'script.js' not in files:
            continue
        html, script = prefix + 'index.html', prefix + 'script.js'
        edit(files, html, '<label data-art="tray">',
             '<div id="preset-choice"><label data-art="tray">')
        edit(files, html, '<label data-art="king">',
             '''<a id="preset-source" hidden target="_blank" rel="noopener noreferrer">Source</a></div>
      <label data-art="king">''')
        edit(files, html, '</head>', '<link rel="stylesheet" href="./source.css">\n</head>')
        edit(files, html, '    <div id="flourish"></div>', '''    <p>For Lully’s <a href="https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=1652">Phaéton</a> and <a href="https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=935">Armide</a>, the basses and figures come from Nicolas Sceaux’s Mutopia editions (<a href="https://creativecommons.org/licenses/by/3.0/">CC BY 3.0</a>). Phaéton supplies the Chaconne and the opening strains of the Bourrée and Marche. Both dances have new second strains. The Bourrée begins with its pickup. The Passacaille from Armide omits the octave drops at cadences. The linked edition of <a href="https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=765">Le Bourgeois gentilhomme</a> is by Nicolas Sceaux (<a href="https://creativecommons.org/licenses/by/2.5/">CC BY 2.5</a>).</p>
    <div id="flourish"></div>''')
        edit(files, script, "  const { text, finish } = write(piece);\n"
             "  whole = PIECES.find((p) => p.k === piece.key && p.m === piece.meter && p.b === text && (p.f ?? '') === (finish ?? ''));",
             "  whole = matchPreset(PIECES, piece);\n  showSource($('preset-source'), whole);")
        edit(files, script, "whole && !looking ? whole.by : lesson(keys));",
             """whole && !looking ? whole.by : lesson(keys));
  if (whole && status.value === whole.by && (status.scrollHeight > status.clientHeight ||
      status.scrollWidth > status.clientWidth)) status.value = phoneCredit(whole);""")
        # The blank menu entry is a placeholder. Selecting it leaves the score intact.
        edit(files, script, "  if (!p) return;\n  const { instrument, ornaments, old, seed } = piece;",
             "  if (!p) { e.target.value = whole?.name ?? ''; return; }\n  const { instrument, ornaments, old, seed } = piece;")
        files[script] += b"\nimport { matchPreset, showSource, phoneCredit } from './source.js';\n"
