"""Expose only verified recordings in the local preview. Absent banks have no substitute."""
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import re


BANKS = Path(__file__).resolve().parents[2] / 'local/instrument_practice/banks'
LABELS = {'viol': 'bass viol'}
KEYS = {'viol': set(range(38,70))}

def mount(files, banks=BANKS):
    available = {}
    for kind in LABELS:
        path = banks / kind / 'manifest.json'
        if not path.exists():
            continue
        raw = path.read_bytes()
        body = json.loads(raw)
        notes = body['notes']
        if (body['instrument'] != kind or set(map(str,KEYS[kind])) != set(notes)
            or not body['credit'] or not all(body[x].startswith('https://') for x in ('url','license'))):
            raise ValueError(f'Incomplete {kind} bank or attribution')
        root = 'recorded/' + kind + '/'
        locations={}
        extra=banks/'tasto/manifest.json'
        if extra.exists():
            color=json.loads(extra.read_bytes())
            if (color.get('technique')!='tasto' or not color.get('notes') or
                not all(body[x]==color[x] for x in ('url','instrument','license'))):
                raise ValueError('Incompatible fingerboard recordings')
            body['credit']+=' Includes sul tasto strokes from the same archive.'
            for key, rows in color['notes'].items():
                for r in rows:
                    course=r.get('course')
                    if course is None:
                        continue
                    if (key not in notes or not 1<=course<=6 or not 0<=r['fret']<=7 or
                            (62,57,52,48,43,38)[course-1]+r['fret']!=int(key) or
                            r['layer'] not in ('p','mf') or not r['file'].startswith('viol-tasto')):
                        raise ValueError('Unsupported sul tasto contact')
                    notes[key].append(dict(r,technique='tasto'))
                    locations[r['file']]=extra.parent
            raw=json.dumps(body,sort_keys=True,allow_nan=False).encode()
        for m, rows in notes.items():
            if not rows:
                raise ValueError(f'No root for {kind} {m}')
            for row in rows:
                name = row['file']
                if not re.fullmatch(r'[A-Za-z0-9._-]+\.flac', name):
                    raise ValueError(name)
                key = root + name
                if key not in files:
                    files[key] = (locations.get(name,path.parent)/name).read_bytes()
                if not files[key].startswith(b'fLaC') or sha256(files[key]).hexdigest() != row['sha256']:
                    raise ValueError(f'Unverified sample {name}')
                if not (20 < row['hz'] < 1000 and 0 < row['gain'] < 100 and row['layer'] in ('p','mf','f')):
                    raise ValueError(f'Bad metadata {name}')
                if kind == 'viol':
                    a,b = row['loop']
                    if not (0 < a < b <= row['release'] < row['seconds']):
                        raise ValueError(f'Bad loop {name}')
        files[root+'manifest.json'] = raw
        available[kind] = sha256(raw).hexdigest()
    return available


def contacts(files):
    """Only request timbres that the sampler can reproduce on the specified course."""
    raw=files.get('recorded/viol/manifest.json',b'{"notes":{}}')
    direct,tasto=set(),set()
    for key,rows in json.loads(raw)['notes'].items():
        for row in rows:
            course=row.get('course')
            if course is None:
                continue
            if row.get('technique')=='tasto':
                tasto.add((int(key),course,('p','mf').index(row['layer'])))
            else:
                direct.add((int(key),course))
    return sorted(direct),sorted(tasto)


def position_index(files):
    direct,tasto=contacts(files)
    return f"\nstring_player.POSITIONS=dict(direct=set({direct!r}), tasto=set({tasto!r}))\n".encode()


def unisson_index(files):
    """Pairs of distinct ordinary strokes, pinned by course, layer and sound."""
    from math import log2
    tuning=(62,57,52,48,43,38)
    raw=files.get('recorded/viol/manifest.json',b'{"notes":{}}')
    notes=json.loads(raw)['notes']
    pairs={}
    for high,key in enumerate(tuning[:-1],1):
        # Open D, A, E, C and G are ordinary quarter-comma fifths or
        # major thirds away from the A415 reference.
        fifths={62:-1,57:0,52:1,48:-3,43:-2}[key]
        hz=415*5**(fifths/4)*2**((key-69-7*fifths)//12)
        for index,layer in enumerate(('p','mf','f')):
            rows=[r for r in notes.get(str(key),()) if r.get('technique')!='tasto'
                  and r.get('layer')==layer and r.get('course') in (high,high+1)]
            if len(rows)!=2:
                continue
            opened,stopped=sorted(rows,key=lambda r:r['course'])
            if (opened['course']!=high or stopped['course']!=high+1 or
                    opened.get('open') is False or stopped.get('open') is not False or
                    opened['sha256']==stopped['sha256'] or opened['source']==stopped['source']):
                continue
            if any(r.get('recordedCourse')!=r['course'] or
                   r.get('fret')!=key-tuning[r['course']-1] or
                   abs(1200*log2(r['hz']/hz))>15 for r in rows):
                continue
            pairs[key,index]=dict(files=[stopped['file'],opened['file']],
                                  hashes=[stopped['sha256'],opened['sha256']],
                                  explicit=bool(opened.get('open')))
    return f"\nstring_player.POSITIONS['unisson']={pairs!r}\n".encode()


def take(files, name, edit):
    # Preserve the original encoding byte for byte for ordinary take links.
    edit(files,name,'const out = [VERSION, rounds]',"""const detailed = notes.some(n => n[3] > 1);
  const out = [notes.some(n => n[3] > 255) ? 3 : detailed ? 2 : VERSION, rounds]""")
    edit(files,name,'out.push(m | (octave ? 128 : 0));',
         'if (detailed) { out.push(m); put(octave); } else out.push(m | (octave ? 128 : 0));')
    edit(files,name,'if (data[0] !== VERSION || !rounds)',"""const detailed = data[0] === 2 || data[0] === 3;
    const tasto = """+json.dumps(contacts(files)[1])+""";
    const busy = [];
    const tuning = [62,57,52,48,43,38];
    if (detailed && piece.instrument !== 'viol') return null;
    if ((!detailed && data[0] !== VERSION) || !rounds)""")
    edit(files,name,'m = key & 127, on = at += get()',"""m = key & 127, tag = detailed ? get() : key >> 7, on = at += get()""")
    edit(files,name,'notes.push([m, on / STEP, off / STEP, key >> 7]);',
         """if (detailed && (key > 127 || tag > (data[0] === 3 ? 511 : 255) || tag < 2 || off > length * STEP + 0.001)) return null;
      if (detailed) {
        const course = (tag >> 1) & 7;
        const layer = (tag >> 4) & 3;
        const fret = m - tuning[course - 1];
        if ((tag & 256) && !tasto.some(([k,c,d]) => k === m && c === course && d === layer)) return null;
        if (!course || course > tuning.length || layer === 3 ||
            fret < 0 || fret > 7 || (fret === 0) !== Boolean(tag & 128) ||
            on < (busy[course] || 0)) return null;
        busy[course] = off;
      }
      notes.push([m, on / STEP, off / STEP, tag]);""")


def install(files, edit):
    available = mount(files)
    choices, credits = [], []
    for kind, label in LABELS.items():
        if kind in available:
            choices.append(f'<option value="{kind}">{label}</option>')
            bank = json.loads(files['recorded/'+kind+'/manifest.json'])
            credits.append(f"""<p>{escape(bank['credit'])} <a href="{escape(bank['url'])}">Recordings</a> · <a href="{escape(bank['license'])}">License</a>.</p>""")
        else:
            choices.append(f'<option value="{kind}" disabled>{label}</option>')
            credits.append(f'<p>The {label} is unavailable until a recording library is installed.</p>')
    for prefix in ('','plain/'):
        take(files, prefix+'take.js', edit)
        html = prefix+'index.html'
        opt = '<option value="harpsichord">harpsichord</option>'
        edit(files,html,opt,opt+''.join(choices))
        edit(files,html,'<p>Voicing, ornaments and timing',
             ''.join(credits)+'<p>String readings may change the bass octave to fit the instrument.</p>\n    <p>Voicing, ornaments and timing')
        edit(files,html,'Both instruments are tuned to A 415 in quarter-comma meantone, so some keys have sour thirds.',
             'The keyboards and open strings use quarter-comma meantone at A 415. Each tied fret spans six strings, so a stopped note can differ slightly from the corresponding key.')
        script = prefix+'script.js'
        files[script] = ('const missingBank = () => '+json.dumps(sorted(set(LABELS)-set(available)))+
                         '.includes(piece.instrument);\n').encode()+files[script]
        edit(files,script,'if (!reading.error) await sounds(reading);',
             'if (!reading.error && !missingBank()) await sounds(reading);')
        for fn in ('play()', 'replay(take)'):
            header = 'async function '+fn+' {'
            edit(files,script,header,header+"""
  if (missingBank()) return say('No recordings for this instrument. Choose another instrument.');""")
        edit(files,script,'async function audition() {','async function audition() {\n  if (missingBank()) return;')
        edit(files,script,'await board.load(new Set([bass, ...steps.flat()]), false);',
             'await board.load(new Set(board.strings ? [bass] : [bass, ...steps.flat()]), false);')
    return available
