"""Build the private MR04 engine, then check its actual MIDI and unpacked replay.

Use .venv/bin/python -B pretrain/microrhythm/grace_player.py all
Run in a fresh output tree. Existing trials are never overwritten.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
import tempfile
import traceback
import zipfile

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]/'local/rhythm'
OUT = BASE/'micro-04'
ENGINE = OUT/'player'
LIVE = OUT/'live'
ARCHIVE = OUT/'Continuo-MR04-Graces.zip'
REFERENCE = BASE/'micro-03/live/prior'
ARMS = ('prior','gestures','context')


def load(path):
    return json.loads(path.read_text())


def save(path, obj):
    path.write_text(json.dumps(obj, indent=1, default=lambda x:x.tolist())+'\n')


def build():
    import runpy
    # Reading the list must not cache the source-tree module in sys.modules.
    identifiers = runpy.run_path(str(HERE/'grace_runtime.py'))['IDS']
    parent = BASE/'micro-01/engine'
    assert not any(p.is_symlink() for p in parent.rglob('*'))
    shutil.copytree(parent, ENGINE, ignore=shutil.ignore_patterns('__pycache__'))
    for path in (HERE/'grace_runtime.py', HERE/'grace_clock.py', HERE/'grace_prior.py',
                 OUT/'gestures.json', OUT/'prior/markings.json'):
        shutil.copyfile(path, ENGINE/path.name)
    index = {x['id']:x for x in load(OUT/'inventory.json')['rows']}
    rows = []
    for key in identifiers:
        x = index[key]
        assert x['admitted'] and x['status']=='playable' and x['steps'][-1]==0
        assert x['context']=='unspecified' or (key=='it-dir-tremolo-sem' and x['next_step']==-1)
        assert not (x.get('hold') or x.get('rest'))
        rows.append({k:v for k,v in x.items() if k not in ('cost','played_examples','fit_weight','bookmass')})
    assert len({tuple(row['steps']) for row in rows})==len(rows)
    save(ENGINE/'contours04.json',rows)
    # MR01's timing adapter expects V20 fields even when an older player
    # is explicitly requested. Leave those earlier modes untouched.
    adapter = ENGINE/'adapter.py'
    code = adapter.read_text()
    assert code.count('not player.profile20')==1
    adapter.write_text(code.replace('not player.profile20', "not getattr(player, 'profile20', False)"))
    path = ENGINE/'voice14.py'
    text = path.read_text()
    # Keep the original proposal, route gate, forced overrides and handoffs.
    # The earlier V17 hook would change the competition between full routes.
    for old, new in (
        ('yield dict(j=j,home=m,keys=keys,on=on,routes=routes,',
         'yield dict(j=j,home=m,keys=keys,on=on,valid04=dict(valid),routes=routes,'),
        ("if 'fork' in self.log[-1] or ", "if 'mr04' in self.log[-1] or 'fork' in self.log[-1] or "),
        ("        result=list(events)\n        if branch['handoff']:", """        if selected=='space' and cfg is None and self.school=='continuo':
            import grace_runtime
            if grace_runtime.enabled:
                new=grace_runtime.replace(self,i,q,events)
                if new is not None:return new
        result=list(events)
        if branch['handoff']:"""),
        ("        if 'fork' in row:\n", """        if 'mr04' in row and row['mr04']['family']!='plain':
            # Only a committed attack may enter the player's route memory.
            actual={(n['m'],n['a']) for n in kb.notes[self.initial:] if n['hand']=='R'}
            assert all((m,t) in actual for m,t in zip(row['keys'],row['onsets']))
            item=(i,'space',row['rank'],tuple(row['keys']),s.cycle)
            self.ops.setdefault(s.local,[]).append(item)
            self.latest=item
        if 'fork' in row:
""")):
        assert text.count(old)==1, old
        text = text.replace(old,new)
    path.write_text(text)
    (ENGINE/'RUN-MR04.md').write_text(README)


def check_contacts(piece, decoded):
    import keyaudit
    notes,tempo,ppq = decoded
    tick = keyaudit.clock(tempo)
    by = {(a,p):b for a,b,p,h in notes if h==2}
    out = []
    for line in piece['voicelines']:
        if 'mr04' not in line:
            continue
        info = line['mr04']
        row = dict(slot=line['slot'], family=info['family'], id=info.get('id'),
                   rank=info['rank'], proposed=info['contacts'], offers=info['options'])
        actual = [(a,by[a,p],p) for a,b,p in info['contacts']]
        row['actual'] = actual
        row['changed_lifts'] = sum(b!=y for (a,b,p),(_,y,_) in zip(info['contacts'],actual))
        row['durations_ms'] = [round((tick(b)-tick(a))/(ppq*1000),3) for a,b,p in actual]
        row['gaps_ms'] = [round((tick(y[0])-tick(x[0]))/(ppq*1000),3) for x,y in zip(actual,actual[1:])]
        lo,hi = info['window']
        assert actual[-1][-1]==info['context'][0]
        assert all(lo<=a<min(b,hi) for a,b,p in actual)
        if info['family']=='plain':
            assert not any(h==2 and p==actual[0][-1] and lo<=a<hi and a!=actual[0][0]
                           for a,b,p,h in notes)
        out.append(row)
    return out


def run(arm, sweep=None):
    assert arm in ARMS
    assert sweep in (None,'sweep','short')
    path = (LIVE/sweep if sweep else LIVE)/arm
    path.mkdir(parents=True, exist_ok=False)
    sys.path.insert(0,str(ENGINE))
    os.chdir(ENGINE)
    import adapter,play,assess10,substitution15,sound19,keyaudit,grace_runtime
    adapter.ARM = 'ornaments'
    grace_runtime.enabled = arm!='prior'
    grace_runtime.use_prior = arm=='context'
    ref = load(REFERENCE/'results.json')
    prompts = {name:x['config'] for name,x in ref.items()}
    prompts['suspension'] = dict(text='C3:53*4 A2:6*4 F2:53*4 G2:4-3*4 C3:53*4',
                                 key='C',meter=4,bpm=88,seed=122201)
    if sweep=='short':
        prompts = {'short-extra-'+str(seed):dict(prompts['short-122201'],seed=seed)
                   for seed in range(122401,122465)}
    if sweep=='sweep':
        prompts = {'sixths-extra-'+str(seed):dict(prompts['sixths-19'],seed=seed)
                   for seed in range(122401,122417)}
    stats = {}
    for name,prompt in prompts.items():
        item = stats[name] = dict(config=prompt, passed=False)
        try:
            piece = play.perform(**prompt)
            mid = assess10.encode(piece)
            (path/(name+'.json')).write_text(json.dumps(piece,default=lambda x:x.tolist()))
            midi = path/(name+'.mid')
            midi.write_bytes(mid)
            mid = midi.read_bytes()
            decoded = keyaudit.decode(mid)
            item.update(digest=sha256(mid).hexdigest(), notes=len(decoded[0]),
                        retries=piece['fingering']['retries'],
                        withdrawals=[[line['slot'],line['withdrawals15']] for line in piece['voicelines']
                                     if line.get('withdrawals15')])
            item['contacts'] = check_contacts(piece,decoded)
            item['entries'] = Counter(line.get('entry14','other') for line in piece['voicelines'])
            item['checks'] = checks = dict(assess10.validate(mid,piece))
            assert not any(checks.get(k,0) for k in ('hard','missing','cadential_gaps','under_145ms','reset_under_48ms'))
            assert substitution15.verify(*decoded,piece['fingering']['assignments'])
            assert not piece['counterpoint']['unprepared']
            if name.startswith('sixths') or name=='named':
                item['sixths'] = sound19.inspect(decoded[0],decoded[2])['alerts']
                assert not item['sixths']
            if name=='suspension':
                assert checks['resolutions']>0
            if name in ref and (arm=='prior' or name in ('single','named')):
                assert item['digest']==ref[name]['digest']
            item['passed'] = True
        except Exception:
            item['failure'] = traceback.format_exc()
        print(arm,name,item['passed'],[r.get('id') for r in item.get('contacts',())],
              item.get('failure','')[-260:],flush=True)
        save(path/'results.json',stats)


README = """# MR04 · optional keyboard ornaments

Use Python 3.14 and NumPy 2.4.2 from the unpacked player directory. Choose once
per process. Both new switches default to False. This example keeps MR01 timing
on the inherited ornament routes and leaves pair timing unchanged.

~~~python
from pathlib import Path
import adapter, grace_runtime, play, assess10
adapter.ARM = 'ornaments'
grace_runtime.enabled = True
piece = play.perform(text='6 6 6 6 6 53', bass='G3 F3 E3 D3 C3 G2',
                     key='G', meter=4, bpm=78, seed=122201)
Path('example.mid').write_bytes(assess10.encode(piece))
~~~

Use the default right='ornaments' with the continuo school. Earlier right-hand
modes without the V20 timing profile now skip the MR01 timing adapter.
Only a freely chosen continuo ornament ending on its principal may change.
The branch can leave the original chord plain. It never adds a new trigger.
The engine keeps earlier handoffs, protected resolutions and the named schools.
The eligible signed contours and source references are in contours04.json.
Their durations, transpositions and family shares are study choices. A short
one-way approach borrows the printed direction and adapts its rhythm. Repeated
keys keep the existing mechanical checks. These are generated performances.

The separate grace_runtime.use_prior switch permits a bounded contextual
adjustment from printed Couperin marks. It is experimental. Transfer to the
held keyboard studies did not beat a frequency comparison. ACoRD timing data
comes from candidate keyboard contacts without historical ornament labels.
Keep the digital edition and ACoRD credits and adaptation terms in SOURCES.md,
the source ledgers and RUN-MR01.md. This local study includes no raw audio.
"""


def delta(path, case, a, b):
    import keyaudit
    left, right = [load(path/k/'results.json')[case] for k in (a,b)]
    assert left['config']==right['config']
    out = dict(same=left.get('digest')==right.get('digest'),
               passed=[left['passed'],right['passed']])
    if not all('digest' in r for r in (left,right)):
        return out
    (ns,t,q),(ms,u,r) = [keyaudit.decode((path/k/(case+'.mid')).read_bytes()) for k in (a,b)]
    out['same_bass_attacks'] = q==r and ([(i,p) for i,j,p,h in ns if h==0]==
                                         [(i,p) for i,j,p,h in ms if h==0])
    for key in ('weak','missing','hard','cadential_gaps','resolutions'):
        out[key+'_change'] = right['checks'].get(key,0)-left['checks'].get(key,0)
    out['new_sixths_alerts'] = [v for v in right.get('sixths',[]) if v not in left.get('sixths',[])]
    def changes(events):
        return Counter([(a,'on',m,h) for a,b,m,h in events]+[(b,'off',m,h) for a,b,m,h in events])
    l,z = changes(ns),changes(ms)
    extra = (l-z)+(z-l)
    if extra:
        first = min(extra)
        out['first_contact'] = first
        out['first_contact_s'] = [keyaudit.clock(tm)(first[0])/(q*1.e6) for tm in (t,u)]
        out['same_tempo_prefix'] = [v for v in t if v[0]<=first[0]]==[v for v in u if v[0]<=first[0]]
        out['changed_on_off'] = sum(extra.values())
    return out


def compare(path):
    sys.path.insert(0,str(ENGINE))
    rows = {k:load(path/k/'results.json') for k in ARMS}
    summary,results = {},{}
    for arm, groups in rows.items():
        contacts = [r for item in groups.values() for r in item.get('contacts',[])]
        summary[arm] = dict(total=len(groups), failed=[k for k,v in groups.items() if not v['passed']],
            slots=sum(r['checks']['slots'] for r in groups.values()),
            entries=sum((Counter(r['entries']) for r in groups.values()), Counter()),
            families=Counter(r['family'] for r in contacts), ids=Counter(r['id'] or 'plain' for r in contacts),
            ranks=Counter(str(r['rank']) for r in contacts if r['family']!='plain'),
            contacts=sum(len(r['actual']) for r in contacts if r['family']!='plain'),
            changed_lifts=sum(r['changed_lifts'] for r in contacts))
    for arm,other in (('prior','gestures'),('gestures','context'),('prior','context')):
        name = arm+'-to-'+other
        result = results[name] = {k:delta(path,k,arm,other) for k in rows[arm]}
        summary[name] = dict(changed=[k for k,v in result.items() if not v['same']],
            new_failures=[k for k,v in result.items() if v['passed']==[True,False]],
            warnings=[k for k,v in result.items() if not v.get('same_bass_attacks') or
                      v['missing_change'] or v['hard_change'] or v['weak_change'] or
                      v['cadential_gaps_change'] or v['resolutions_change'] or v['new_sixths_alerts']])
    save(path/'compare.json',results)
    save(path/'summary.json',summary)
    print(path.name,json.dumps(summary,ensure_ascii=False))


REPLAY = """
from pathlib import Path
import sys, json, hashlib
import grace_runtime, adapter, assess10, play, substitution15, keyaudit
assert not grace_runtime.enabled and not grace_runtime.use_prior
assert Path(grace_runtime.__file__).parent==Path.cwd()
adapter.ARM='ornaments'
grace_runtime.enabled=sys.argv[1]!='prior'
grace_runtime.use_prior=sys.argv[1]=='context'
hashes={}
for key,prompt in json.load(sys.stdin).items():
    p=play.perform(**prompt)
    m=assess10.encode(p)
    assert substitution15.verify(*keyaudit.decode(m),p['fingering']['assignments'])
    hashes[key]=hashlib.sha256(m).hexdigest()
print(json.dumps(hashes))
"""


def package():
    with zipfile.ZipFile(ARCHIVE,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for src in sorted(ENGINE.rglob('*')):
            if src.is_file() and '__pycache__' not in src.parts:
                assert not src.is_symlink() and src.suffix not in ('.mid','.wav','.ogg','.mp3','.flac','.pdf','.zip')
                z.write(src,src.relative_to(ENGINE))
        z.write(OUT/'PLAN.md','MR04-PLAN.md')
        z.writestr('README.md','See [RUN-MR04.md](RUN-MR04.md) for the optional player and [SOURCES.md](SOURCES.md) for credits and adaptation terms. Local testing only.\n')
    data = dict(sha256=sha256(ARCHIVE.read_bytes()).hexdigest(),replays={})
    with tempfile.TemporaryDirectory(dir=LIVE) as tmp, zipfile.ZipFile(ARCHIVE) as z:
        assert z.testzip() is None
        z.extractall(tmp)
        cmd = [sys.executable,'-B','-E','-s','-c']
        from concurrent.futures import ThreadPoolExecutor
        def replay(arm):
            trials = load(LIVE/arm/'results.json')
            # Reproduce all matched comparisons, including failed cases.
            for path in ('sweep','short'):
                trials.update(load(LIVE/path/arm/'results.json'))
            prompts = {k:r['config'] for k,r in trials.items()}
            got = json.loads(subprocess.check_output(cmd+[REPLAY,arm],input=json.dumps(prompts),
                                                      cwd=tmp,text=True))
            return {k:dict(digest=got[k],matched=r['digest']==got[k],
                           original_passed=r['passed']) for k,r in trials.items()}
        with ThreadPoolExecutor(max_workers=3) as pool:
            for arm,results in zip(ARMS,pool.map(replay,ARMS)):
                data['replays'][arm] = results
                save(LIVE/'package.json',data)
                assert all(v['matched'] for v in results.values())
                print(arm,'replayed',len(results),flush=True)
        control = '''
import play,adapter,grace_runtime,assess10,hashlib,json,sys
cfg=json.load(sys.stdin)
out={}
for case in ('practice','hands','santamaria','diruta','couperin'):
    old=case in ('practice','hands')
    trial=dict(cfg,right=case) if old else dict(cfg,rh_options={'school':case})
    digests=out[case]=[]
    for arm in (['baseline','ornaments'] if old else ['ornaments']):
        adapter.ARM=arm
        for enabled in [False,True]:
            grace_runtime.enabled=enabled
            grace_runtime.use_prior=enabled
            midi=assess10.encode(play.perform(**trial))
            digests.append(hashlib.sha256(midi).hexdigest())
print(json.dumps(out))
'''
        prompt = load(LIVE/'prior/results.json')['short-122201']['config']
        data['controls'] = json.loads(subprocess.check_output(cmd+[control],input=json.dumps(prompt),
                                                                 cwd=tmp,text=True))
        save(LIVE/'package.json',data)
        assert all(len(set(hashes))==1 for hashes in data['controls'].values())
        demo = (Path(tmp)/'RUN-MR04.md').read_text().split('~~~python')[1].split('~~~')[0]
        subprocess.check_call(cmd+[demo],cwd=tmp)
        data['demo_digest'] = sha256((Path(tmp)/'example.mid').read_bytes()).hexdigest()
        assert data['demo_digest']==data['replays']['gestures']['short-122201']['digest']
    save(LIVE/'package.json',data)


if __name__=='__main__':
    task = sys.argv[1] if len(sys.argv)>1 else 'all'
    if task in ARMS:
        run(task,*sys.argv[2:])
    elif task not in ('build','compare','package','all'):
        raise ValueError(task)
    if task in ('build','all'):
        build()
    if task=='all':
        for bundle in ([],['sweep'],['short']):
            for arm in ARMS:
                subprocess.run([sys.executable,'-B',__file__,arm,*bundle],check=True)
    if task in ('compare','all'):
        for root in (LIVE,LIVE/'sweep',LIVE/'short'):
            compare(root)
    if task in ('package','all'):
        package()
