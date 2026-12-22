"""Index historical readings and execution limits. Read-only on the V17 archive."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'local/work/v20'
BOOKS = ROOT / 'local/outputs/Ornament-Sources'
OUT = ROOT / 'local/rhythm/micro-04'
SOURCES = {
    'Anglebert.pdf': ('French', 'J.-H. d’Anglebert · Pièces de clavecin, 1689'),
    'Couperin.pdf': ('French', 'François Couperin · L’Art de toucher le clavecin'),
    'Bach-JS.pdf': ('German', 'J. S. Bach · Clavier-Büchlein for Wilhelm Friedemann'),
    'Bach-CPE.pdf': ('German', 'C. P. E. Bach · Versuch, I, 1753'),
    'Marpurg.pdf': ('German', 'F. W. Marpurg · Anleitung zum Clavierspielen, 1755'),
    'Diruta.pdf': ('Italian', 'Girolamo Diruta · Il Transilvano'),
    'Frescobaldi.pdf': ('Italian', 'Girolamo Frescobaldi · Toccate e partite, I'),
    'Santa-Maria-I.pdf': ('Spanish', 'Tomás de Santa María · Arte de tañer fantasía, I, 1565'),
    'Couperin-Diemer.pdf': ('Later edition', 'Louis Diémer · Couperin, Pièces de clavecin, I'),
    'Santa-Maria-II.pdf': ('Context', 'Tomás de Santa María · Arte de tañer fantasía, II'),
    'Najah.pdf': ('Context', 'T. Al-Bakri and A. Madi · Study of Saint Lambert'),
    'Tartini.pdf': ('Context', 'Giuseppe Tartini · Treatise on the Ornaments of Music, tr. S. Babitz'),
    'Praetorius-I.pdf': ('Context', 'Michael Praetorius · Syntagma musicum, I'),
    'Shinners.html': ('Context', 'Evan Shinners · Frescobaldi’s Rules for the Keyboardist'),
}

# New catalogue references only. None is a training execution or an invented attack.
SUPPLEMENT = [
    ('fr-a-301', 'Anglebert.pdf', 6, 'Cheute sur une note', 'Multiple parts. A delayed entry above a sounding key.'),
    ('fr-a-302', 'Anglebert.pdf', 6, 'Cheute sur deux notes', 'Layered entries with retained tones.'),
    ('fr-a-305', 'Anglebert.pdf', 6, 'Arpegé · III.5', 'Spread a three-note grip from below. Keep the lower contact.'),
    ('fr-a-306', 'Anglebert.pdf', 6, 'Arpegé · III.6', 'Spread the grip from above and retain the top.'),
    ('fr-a-307', 'Anglebert.pdf', 6, 'Arpegé · III.7', 'Four-part ascending spread with overlapping contacts.'),
    ('fr-a-308', 'Anglebert.pdf', 6, 'Arpegé · III.8', 'Four-part descending spread with overlapping contacts.'),
    ('fr-a-accomp', 'Anglebert.pdf', 134, 'Accompaniment · chord strokes', 'Spread upper notes against a written bass. Compare the distinction between instruments on PDF 132.'),
    ('fr-c-asp', 'Couperin.pdf', 22, 'Aspiration', 'Lift the marked note early. No extra attack.'),
    ('fr-c-sus', 'Couperin.pdf', 22, 'Suspension', 'Leave silence before the marked attack. The delay is open.'),
    ('de-js-13', 'Bach-JS.pdf', 8, 'Idem · last cell', 'Uncertain ending by the binding. No guessed pitch or value.'),
    ('de-cpe-nach', 'Bach-CPE.pdf', 83, 'Triller mit Nachschlag', 'Closing motion after the shake. Separate the following note when the phrase calls for it.'),
    ('de-cpe-slow', 'Bach-CPE.pdf', 111, 'Slow mordent-like figure · §15', 'Context includes pauses and fermatas. The author distinguishes it from the regular mordent.'),
    ('de-cpe-anschlag', 'Bach-CPE.pdf', 111, 'Anschlag', 'Two approaches to the principal. Repeat a preceding note or start a step below, then approach from above. See also PDF 112.'),
    ('de-cpe-slide', 'Bach-CPE.pdf', 115, 'Schleifer', 'Two or three slurred preparatory notes fill a leap. The dotted form needs separate timing, PDF 118–119.'),
    ('de-cpe-schnell', 'Bach-CPE.pdf', 119, 'Schneller', 'Quick upper excursion between two principal attacks. See plate VI, PDF 504.'),
    ('de-cpe-hold', 'Bach-CPE.pdf', 120, 'Verzierungen der Fermaten', 'Choose a fermata expansion or leave the pause plain according to its placement, PDF 121 and 504.'),
    ('de-ma-beb', 'Marpurg.pdf', 58, 'Bebung', 'Inflect a sustained sound. A plucked harpsichord key cannot execute the pressure effect.'),
    ('de-ma-accent', 'Marpurg.pdf', 58, 'Accent · Vorschlag', 'A preceding auxiliary delays arrival. Distinguish the single approach from a Doppelvorschlag.'),
    ('de-ma-nach', 'Marpurg.pdf', 58, 'Accent · Nachschlag', 'A following passing tone leaves the principal.'),
    ('de-ma-tied', 'Marpurg.pdf', 68, 'Tied upper preparation · IV.31', 'Continue the previous upper key without restriking. Contrast IV.30 on PDF 103.'),
    ('de-ma-v12', 'Marpurg.pdf', 70, 'Abgeschnappter Mordent', 'Simultaneous lower neighbor and principal, then release the auxiliary alone. See also PDF 106.'),
    ('de-ma-brech', 'Marpurg.pdf', 71, 'Zergliederung oder Brechung', 'Sound the notes of a grip in succession and retain them. Upward and downward forms on PDF 72.'),
    ('de-ma-accent-break', 'Marpurg.pdf', 72, 'Accentuierte Brechung', 'A slide within a broken chord. See also variants with a simultaneous mordent or preceding ornament.'),
    ('it-dir-crome', 'Diruta.pdf', 11, 'Tremoletti sopra le crome · right page', 'The alternation falls on different positions in a run. Preserve surrounding notes and syncopation.'),
    ('it-fresc-rule', 'Frescobaldi.pdf', 5, 'Trillo against passaggio', 'Different rates in the two hands, with space for the end. A performance instruction.'),
    ('it-sm-held', 'Santa-Maria-I.pdf', 106, 'Held-principal quiebro', 'The principal remains down. No written sequential realization to copy.'),
    ('it-sm-forbidden', 'Santa-Maria-I.pdf', 103, 'Redoble · excluded form', 'Two whole-tone neighbors are expressly excluded here. Never a positive example.'),
    ('it-sm-counterpoint', 'Santa-Maria-II.pdf', 106, 'Division over bass', 'See also PDF 107. The metrical position and counterpoint constrain the moving part.'),
    ('fr-sl-tr', 'Najah.pdf', 24, 'Saint Lambert · tremblement', 'Secondary source, example 4. Alternating fingers on adjacent keys.'),
    ('fr-sl-pi', 'Najah.pdf', 24, 'Saint Lambert · pincé', 'Secondary source, example 5. No primary execution transcribed.'),
    ('fr-sl-ha', 'Najah.pdf', 24, 'Saint Lambert · harpège', 'Secondary source, example 6. Chord spread.'),
    ('fr-sl-co', 'Najah.pdf', 24, 'Saint Lambert · coulé', 'Secondary source, example 7. Connecting motion.'),
    ('it-ta-app', 'Tartini.pdf', 7, 'Appoggiatura', 'Long and short approaches are discussed through PDF 11. String context.'),
    ('it-ta-tr', 'Tartini.pdf', 12, 'Trill', 'Endings and scales differ with the cadence and continuation. See PDF 12–14.'),
    ('it-ta-vib', 'Tartini.pdf', 15, 'Vibrato', 'Pitch undulation on a sustained sound. Instrument-specific, PDF 15–16.'),
    ('it-ta-mord', 'Tartini.pdf', 17, 'Simple and compound mordent', 'Percussive approach, PDF 17–19. No direct keyboard attack measurements.'),
    ('de-pra-ref', 'Praetorius-I.pdf', None, 'Volume I', 'Reference only. No sampled keyboard ornament table identified.'),
    ('it-sh-rule', 'Shinners.html', None, 'Translation of performance directions', 'Read against Frescobaldi PDF 5. Duplicate advice adds no independent example.'),
]


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def cause(r):
    if r['school']=='editorial':
        return 'Later editorial comparison'
    if r['source']=='Frescobaldi.pdf':
        return 'Tied-in score passage'
    if r.get('playable') is False:
        return 'Needs the setting described in the note'
    if any(a==b for a,b in zip(r['steps'],r['steps'][1:])):
        return 'Requires a renewed attack on the same pitch'
    if any(abs(a-b)>1 for a,b in zip(r['steps'],r['steps'][1:])):
        return 'Contains a leap outside the adjacent-key filter'
    return 'Outside the single-line admission rules'


def notation(r):
    path = ' '.join('0' if v==0 else f'{v:+d}' for v in r['steps'])
    return path if r.get('next_step') is None else path+f" → {r['next_step']:+d}"


def build():
    docs = {x['file']:x for x in json.loads((BOOKS/'manifest.json').read_text())}
    assert docs=={x['file']:x for x in json.loads((BASE/'corpus17/library.txt').read_text())}
    assert docs.keys()==SOURCES.keys()
    for name, src in docs.items():
        assert digest(BOOKS/name)==src['sha256'], name
        src.update(tradition=SOURCES[name][0], title=SOURCES[name][1])
    model = BASE/'models/plates17.json'
    plates = {r['id']:r for r in json.loads(model.read_text())['entries']}
    played = Counter(re.findall(r' · ((?:fr|de|it)-[\w-]+) \|', (BOOKS/'Played.md').read_text()))
    assert played and not (played.keys()-plates.keys())
    files = sorted((BASE/'corpus17').glob('*.json'))
    rows = [r for f in files for r in json.loads(f.read_text())]
    historical = [r for r in rows if r['school']!='editorial']
    assert len(rows)==len({r['id'] for r in rows})==298 and len(historical)==290
    assert len(plates)==156
    support = Counter(r['source'] for r in historical)
    for r in rows:
        entry = plates.get(r['id'])
        if entry:
            assert all(entry.get(k)==v for k,v in r.items())
        assert len(r['steps'])==len(r['weights'] or r['steps'])
        assert 1<=r['page']<=docs[r['source']]['pages']
        r.update(url=docs[r['source']]['url']+'#page='+str(r['page']),
                 pitch_function=notation(r), fit_weight=12/support[r['source']] if r['school']!='editorial' else 0,
                 bookmass=entry['bookmass'] if entry else None, cost=entry['cost'] if entry else None,
                 played_examples=played[r['id']], admitted=bool(entry),
                 status='editorial' if r['school']=='editorial' else 'playable' if entry else 'context required',
                 limit=None if entry else cause(r))
    more=[]
    for key,book,page,label,fn in SUPPLEMENT:
        state=('context' if SOURCES[book][0]=='Context' else
               'doubtful' if key in ('de-js-13','de-ma-beb') else
               'prohibited' if key=='it-sm-forbidden' else 'missing')
        more.append(dict(id=key,source=book,page=page,label=label,pitch_function=fn,
                         status=state,weights=None,steps=None,fit_weight=0,admitted=False,
                         url=docs[book]['url']+(f'#page={page}' if page else '')))
    assert len({r['id'] for r in rows+more})==len(rows)+len(more)
    groups=defaultdict(list)
    for r in rows:
        groups[r['source'],r['label']].append(r)
    labels=[dict(source=k,label=label,ids=[r['id'] for r in rr],pages=sorted({r['page'] for r in rr}),
                 classes=sorted({r['family'] for r in rr}),admitted=sum(r['admitted'] for r in rr),
                 with_weights=sum(r['weights'] is not None for r in rr))
            for (k,label),rr in groups.items()]
    totals=dict(historical=len(historical),editorial=len(rows)-len(historical),
                historical_labels_by_source=sum(1 for k,_ in groups if support[k]),
                distinct_historical_labels=len({r['label'] for r in historical}),
                historical_steps=len({tuple(r['steps']) for r in historical}),
                weighted=sum(r['weights'] is not None for r in historical), admitted=len(plates),
                played_ids=len(played), played_examples=sum(played.values()),
                supplementary=len(more), classes=Counter(r['family'] for r in historical))
    guide=[
        'The eight historical sources contributed 290 readings. Among these, 164 are directed glosas from one teaching table. The other 126 include short graces, compound figures and divisions. Eight later Diémer readings are separate.',
        'The archive keeps 109 source and label combinations across the historical material. The same word may cover several realizations, and a label may merely name a variant, duration or destination. For example, Cadence is a turn in J. S. Bach and a longer compound figure in d’Anglebert.',
        'The old fit grouped these readings into six broad classes. The 156 rows in its playback library still had to pass time, contact, voice and destination checks. Playable below means admitted to that V17 library only. The current reader has its own gesture rules and does not ship the plate list.',
        'The listener preferred V14 and V15 to V17 overall. The archived decision supplies no preference for any individual ornament. See the [V18 assessment](../../work/v18/EXPERIMENT.md).',
        'Numbers are diatonic staff positions from the principal at 0. An arrow gives a separate following destination. Written weights include the last value. Open means the reading does not fix the ratio. Unequal touches cannot be inferred directly from an engraved ratio.',
        'The [full index](inventory.json) retains notes on ties, simultaneous keys, rests, accidentals and context. It gives the old fit weight of 12 divided by the number of historical rows in the source, and the separate candidate prior and cost where available. These describe the archived model. None measures historical frequency.',
        'A star marks an ID present in the [generated playback ledger](../../outputs/Ornament-Sources/Played.md). Absence from that selection does not establish impossibility. PDF references count leaves from the start of the file.',
    ]
    lines=['# Ornament readings by source','',*sum(([s,''] for s in guide),[]),
           '| Source | Catalogue labels | Examples | Written weights | V17 playable | IDs in playback ledger |',
           '|---|---:|---:|---:|---:|---:|']
    for k,(school,title) in SOURCES.items():
        rr=[r for r in rows if r['source']==k]
        if rr:
            lines.append(f"| {title} | {len({r['label'] for r in rr})} | {len(rr)} | {sum(r['weights'] is not None for r in rr)} | {sum(r['admitted'] for r in rr)} | {sum(bool(r['played_examples']) for r in rr)} |")
    lines+=['','## Scope of the audit','',
            'All three existing transcription collections and the fourteen reference files were indexed and checked against their manifests. The supplementary entries identify omissions, instructions and uncertain readings. They add no training rows. This catalogue covers the archived examples and selected additional material. Some untranscribed plates, less legible figures, simultaneous parts, contraindications and alternate fingerings remain outside it. The Saint Lambert reference is a secondary study.','']
    for k,(school,title) in SOURCES.items():
        rr=[r for r in rows if r['source']==k]
        extra=[r for r in more if r['source']==k]
        lines += [f"## {school} · [{title}]({docs[k]['url']})",'']
        if extra:
            lines+=['| Additional material | Reference | Status | What the hand or line must do |','|---|---|---|---|']
            for r in extra:
                page=f"[{r['page']}]({r['url']})" if r['page'] else '—'
                lines.append(f"| {r['label']} | {r['id']} · {page} | {r['status']} | {r['pitch_function']} |")
            lines+=['']
        if rr:
            lines+=['| Name in the catalogue | ID · PDF | Class | Staff steps → destination | Written weights | V17 |','|---|---|---|---|---|---|']
            for r in sorted(rr,key=lambda x:x['page']):
                weights=' '.join(map(str,r['weights'])) if r['weights'] else 'open'
                star=' ★' if r['played_examples'] else ''
                lines.append(f"| {r['label']} | {r['id']}{star} · [{r['page']}]({r['url']}) | {r['family']} | `{notation(r)}` | {weights} | {r['status']} |")
            lines+=['']
    OUT.mkdir(exist_ok=True,parents=True)
    inventory=dict(summary=totals,guide=guide,sources=docs,labels=labels,rows=rows,supplement=more,
                   inputs={str(p.relative_to(ROOT)):digest(p) for p in [*files,model,BOOKS/'Played.md']})
    (OUT/'inventory.json').write_text(json.dumps(inventory,ensure_ascii=False,indent=2)+'\n')
    (OUT/'inventory.md').write_text('\n'.join(lines)+'\n')
    print(totals)


if __name__=='__main__':
    build()
