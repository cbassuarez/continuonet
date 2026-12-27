"""Seal an elapsed-time reader from the pinned R059 tree."""
from pathlib import Path
from hashlib import sha256
import json, sys, shutil, zipfile
D = Path(__file__).resolve().parent
L = D.parents[1] / 'local/round060'
sys.path.insert(0, str(D.parent))
from round025.build import edit, hashes, seal
PIN = '165370a8911a3060c3e9a500154317c185edb877d565ed173841fb3798d4f515'
BASE = L.parent / 'round059/player-eb77261b36e2.zip'


def replace(path, start, stop, new):
    text = path.read_text()
    first = text.index(start)
    edit(path, text[first:text.index(stop,first)], new)


def stage(player):
    assert sha256(BASE.read_bytes()).hexdigest() == PIN
    with zipfile.ZipFile(BASE) as z:
        files = json.loads(z.read('r059/manifest.json'))['files']
        z.extractall(player, sorted(files))
    assert hashes(player) == files
    dest = player / 'r060'
    dest.mkdir()
    for name in ('motion60.py','recordings/motor.json'):
        shutil.copyfile(D / name, dest / Path(name).name)
    reader = player / 'reader.py'
    for before, after in [('ContinuoNet R059','ContinuoNet R060'),('def round059(','def round060('),
         ('round058 = round059','round058 = round059 = round060'),
         ('verified59 = verified58','verified60 = verified59 = verified58'),("model='R059'","model='R060'")]:
        edit(reader, before, after)
    stroke = player / 'r024/strokes/strokes24.py'
    edit(stroke, "trace['model']!='R059'", "trace['model']!='R060'")
    edit(stroke, 'untreated R059 reference', 'untreated R060 reference')

    curve = player / 'r059/free59.py'
    replace(curve, 'def curve(', 'def run(', 'from r060.motion60 import interval as curve, gap\n\n\n')
    edit(curve,"    t, j = previous['carry59'] if previous else (a,0)","""    t,j,trail = previous['carry59'] if previous else (a,0,[])
    recent = trail.copy()
    if event == start+1 and request.get('bridge')=='repeat':
        recent=[]""")
    edit(curve,"        t += round(curve(p.env.seed,start,mode,j)*SECOND)","""        # Feedback uses quantized, accepted strikes. An attack moved to
        # the next harmony cannot enter memory in the old one.
        if active and active[-1]==t:
            recent.append(a+round((t-a)/kb.mpb)*kb.mpb)
            recent=recent[-4:]
        history=[(v-u)/SECOND for u,v in zip(recent,recent[1:])]
        t += round(gap(p.env.seed,start,mode,j,history)*SECOND)""")
    edit(curve,'    return times, [t,j]',"""    return times, [t,j,(trail+[a+(x-p.a)*kb.mpb for x in times])[-4:]]""")
    flow=player/'r054/flow54.py'
    edit(flow, '        orders=[order]', """        from r060 import motion60
        wide=motion60.ranges(keys,previous,e.seed,j,len(onset),incoming,order)
        orders=[order] if request.get('compact') else [*wide,order]""")
    edit(flow,'        if incoming:\n            cycle=', '        if incoming and not (proposal and len(cycle)==len(times)):\n            cycle=')
    edit(flow,'                ranks=ranks,proposal=',"""                expanded=bool(proposal and len(cycle)==len(times)),
                ranks=ranks,proposal=""")
    # Search both for width with shorter releases and for longer contact
    # with a smaller moving span. A bound cadence can require the home grip.
    edit(flow,'    for order in orders:',"""    orders=list(orders)
    gates=(1.92,1.37)
    options=([(o,g) for g in gates for o in orders] if request.get('connected')
             else [(o,g) for o in orders for g in gates])
    for order,gate in options:""")
    body=flow.read_text()
    tail=body[body.index('        for gate in (1.92,1.37):'):]
    edit(flow,tail,'\n'.join(line[4:] for line in tail.split('\n')[1:]))
    # If the path cannot survive a full physical read, try the same
    # motion preferring overlap. Verify the entire result again.
    perform=player/'r054/perform54.py'
    edit(perform,'                for flow,last in plans:',"""                attempts=[]
                for flow,last in plans:
                    attempts.append((flow,last))
                    if flow and flow['mode']=='wave':
                        attempts.append((dict(flow,connected=True),last))
                        attempts.append((dict(flow,compact=True),last))
                for flow,last in attempts:""")
    note = player / 'README.md'
    note.write_text('# R060 · Recorded keyboard timing\n\nResearch only. All R059 credits apply.\n\n'+note.read_text())


if __name__ == '__main__':
    p = seal(stage, L, PIN, '060')
    spec = dict(source=p.name, parent=PIN, checkpoint=json.loads((p / 'r060/manifest.json').read_bytes())['sha256'],
                after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D / 'candidate.json').write_text(json.dumps(spec, indent=1) + '\n')
    print(p)
