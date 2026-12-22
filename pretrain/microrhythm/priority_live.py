"""MR05. Build a private player, audit both arms, and replay in a clean directory.

Run from the project root in a fresh study tree with
.venv/bin/python -B pretrain/microrhythm/priority_live.py all
"""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import json
import os
import shutil
import subprocess
import sys
import tempfile
import traceback
import zipfile

HERE = Path(__file__).resolve().parent
RHYTHM = HERE.parents[1]/'local/rhythm'
PREV = RHYTHM/'micro-04'
OUT = RHYTHM/'micro-05'
PLAYER = OUT/'player'
LIVE = OUT/'live'
ZIP = OUT/'Continuo-MR05-Placement.zip'
ARMS = ('prior','priority')


def load(path):
    return json.loads(path.read_text())


def save(path,x):
    path.write_text(json.dumps(x,indent=1,default=lambda v:v.tolist())+'\n')


def cases():
    reference = load(PREV/'hands/results.json')
    for label,item in load(PREV/'live/gestures/results.json').items():
        assert item['config']==reference[label]['config']
        yield label,item['config']
    yield 'compound',dict(text='C3:53*1.5 G2:53*1.5 | A2:6*1.5 F2:53*1.5 | G2:53*1.5 C3:53*1.5',
                          meter='6/8',bpm=82,key='C',seed=122205)
    yield 'ground',dict(text='C3:53*3 | A2:6*3 | F2:53*3 | G2:4-3*3',
                        meter='3/4',passes=3,finish='C3:53*3',bpm=85,key='C',seed=122205)


def build():
    parent = PREV/'player'
    assert not any(f.is_symlink() for f in parent.rglob('*'))
    shutil.copytree(parent,PLAYER,ignore=shutil.ignore_patterns('__pycache__'))
    for f in [HERE/'grips04.py',HERE/'priority.py',HERE/'priority_runtime.py',OUT/'positions.json']:
        shutil.copyfile(f,PLAYER/f.name)
    shutil.copyfile(PREV/'hands/HOWTO.md',PLAYER/'HANDS-MR04.md')
    path = PLAYER/'voice20.py'
    src = path.read_text()
    old = '        return super().decide14(i,head,z,features)'
    new = """        import priority_runtime as placement
        if not placement.enabled and placement.trace is None:
            return super().decide14(i,head,z,features)
        biased,detail=placement.adjust(self,i,head,z)
        decision=super().decide14(i,head,biased,features)
        placement.remember(self,detail,decision)
        return decision"""
    assert src.count(old)==1
    path.write_text(src.replace(old,new))
    (PLAYER/'README.md').write_text(README)


def contacts(piece,decoded):
    from grace_player import check_contacts
    lines = check_contacts(piece,decoded)
    notes,tempo,ppq = decoded
    # Match the whole committed plan, including any early physical lifts.
    actions = sorted((round(q['on']*ppq),round(q['end']*ppq),q['m'],
                      0 if q['bass'] else 1 if q['hand']=='L' else 2) for q in piece['actions'])
    assert actions==notes
    right = {(a,m):b for a,b,m,h in notes if h==2}
    touches = []
    for line in piece['voicelines']:
        if 'grip04' in line:
            g = line['grip04']
            heard = [(a,right[a,m],m) for a,b,m,h,k,_ in g['proposal'] if h=='R']
            base = [right[a,m] for a,b,m,h,k,_ in g['proposal'] if h=='R' and k!='grip04']
            if g['id'] in ('fr-a-207','fr-a-208','it-gas-3','it-gas-4'):
                assert max(a for a,b,m in heard)<min(base)
            touches.append(dict(slot=line['slot'],id=g['id'],heard=heard))
    return dict(lines=lines,touches=touches)


def resolutions(piece,decoded):
    notes,_,ppq = decoded
    out = []
    slots = piece['structure']
    for s,t in zip(slots,slots[1:]):
        if s['text']!='4' or t['text']!='3' or s['b']!=t['b']:
            continue
        start,bound = round(s['t']*ppq),round(t['t']*ppq)
        ties = [(a,m,n,b) for a,e,m,h in notes if h==2 and a<start and e==bound and (m-s['b'])%12==5
                for x,b,n,l in notes if l==2 and x==bound and m-n in (1,2)]
        out.append(dict(start=start,boundary=bound,held_to_third=ties))
    return out


def run(arm,stress=False):
    path = (LIVE/'stress' if stress else LIVE)/arm
    path.mkdir(parents=True,exist_ok=False)
    sys.path.insert(0,str(PLAYER))
    os.chdir(PLAYER)
    import grips04,assess10,keyaudit,substitution15,sonority9,sound19,priority_runtime
    priority_runtime.enabled = arm=='priority'
    reference = load(PREV/'hands/results.json')
    stats = {}
    main = dict(cases())
    prompts = ({k:r['config'] for k,r in reference.items() if k not in main} if stress else main)
    for name,prompt in prompts.items():
        row = stats[name] = dict(config=prompt,passed=False)
        priority_runtime.trace = []
        try:
            p = grips04.perform(**prompt)
            save(path/(name+'.json'),p)
            target = path/(name+'.mid')
            target.write_bytes(assess10.encode(p))
            data = target.read_bytes()
            decoded = keyaudit.decode(data)
            row.update(digest=sha256(data).hexdigest(),notes=len(decoded[0]),
                       gates=[v for line in p['voicelines'] for v in line.get('priority05',())],
                       entries=Counter(line.get('entry14','other') for line in p['voicelines']),
                       retries=p['fingering']['retries'],
                       withdrawals=[[line['slot'],line['withdrawals15']] for line in p['voicelines']
                                    if line.get('withdrawals15')])
            row['checks'] = dict(assess10.validate(data,p))
            row['sonority'] = sonority9.analyze(data,p)['summary']
            row.update(contacts(p,decoded))
            row['held'] = resolutions(p,decoded)
            assert substitution15.verify(*decoded,p['fingering']['assignments'])
            assert not p['counterpoint']['unprepared']
            assert not any(row['checks'].get(k) for k in ('hard','missing','cadential_gaps','under_145ms','reset_under_48ms'))
            if name in ('suspension','ground'):
                assert len(row['held'])==(3 if name=='ground' else 1)
                assert all(v['held_to_third'] for v in row['held'])
            if name.startswith('sixths') or name=='named':
                row['sixths'] = sound19.inspect(decoded[0],decoded[2])['alerts']
                assert not row['sixths']
            if name in reference and (arm=='prior' or name in ('single','named')):
                assert row['digest']==reference[name]['digest']
                assert data==(PREV/'hands'/(name+'.mid')).read_bytes()
            row['passed'] = True
        except Exception:
            row['failure'] = traceback.format_exc()
        row['all_calls'] = len(priority_runtime.trace)
        save(path/(name+'-attempts.json'),priority_runtime.trace)
        print(arm,name,row['passed'],len(row.get('gates',[])),row['all_calls'],row.get('failure','')[-190:],flush=True)
        save(path/'results.json',stats)


README = """# MR05 · Optional ornament placement

Use a dedicated process in the unpacked folder, Python 3.14 and NumPy 2.4.2.

~~~python
from pathlib import Path
import priority_runtime, grips04, assess10
priority_runtime.enabled = True
piece = grips04.perform(text='6 6 6 6 6 53', bass='G3 F3 E3 D3 C3 G2',
                        key='G', meter=4, bpm=78, seed=122201)
Path('example.mid').write_bytes(assess10.encode(piece))
~~~

The new preference defaults to off. Calling grips04.perform selects the MR04
study player. The original play.perform defaults are unchanged. For an explicitly
chosen dance set priority_runtime.style before calling, for example to 'gavotte'.
The default is unspecified. A title never sets it. Supply the actual meter as a
string such as '3/2' or '6/8'. An integer meter counts quarters.

The branch only adjusts an already feasible ornament choice and the rank of
its planned pitch in the mixed continuo school. Its score is centered against
written opportunities at that rank with equal duration. Eligibility at the
current attack comes from the live player. A comparison site need only pass
score-based protection rules. Free and plain actions remain possible. No
gesture type or quantity is prescribed. Subsequent hearing and physical
repairs can change the rest of a performance. This is an experimental
transfer of relative preferences estimated from Couperin markings.

Retain SOURCES.md, the source ledgers and adaptation terms. The DCMLab editions
credited under V20 supply the new contrasts and fitted weights. The ACoRD and
score adaptations retain the noncommercial, attribution and share-alike terms
there. HANDS-MR04.md describes the earlier experimental hand controls.
"""


def first_change(left,right,probability=False):
    def brief(g):
        if not g:
            return None
        return {k:g[k] for k in ('slot','head','ranks','chosen','probabilities','tilt')}
    keys = ['slot','head','ranks','chosen']
    if probability:
        keys.append('probabilities')
    from itertools import zip_longest
    for j,(x,y) in enumerate(zip_longest(left,right)):
        if not x or not y or any(x[k]!=y[k] for k in keys):
            return dict(index=j,prior=brief(x),priority=brief(y),
                        matched_inputs=bool(x and y and x['slot']==y['slot'] and x['head']==y['head']
                                             and x['ranks']==y['ranks'] and x['scores']==y['scores']))
    return None


def compare(path):
    sys.path.insert(0,str(PLAYER))
    import keyaudit
    rows = {arm:load(path/arm/'results.json') for arm in ARMS}
    reference = load(PREV/'hands/results.json')
    assert list(rows['prior'])==list(rows['priority'])
    result = {}
    for name,a in rows['prior'].items():
        b = rows['priority'][name]
        assert a['config']==b['config']
        comp = result[name] = dict(passed=[a['passed'],b['passed']],
                                   inherited=reference.get(name,{}).get('passed'))
        if name in reference:
            comp['prior_exact'] = a.get('digest')==reference[name]['digest']
        if any('digest' not in x for x in (a,b)):
            continue
        tries = [load(path/arm/(name+'-attempts.json')) for arm in ARMS]
        comp.update(unchanged=a['digest']==b['digest'],
            first_probability=first_change(a['gates'],b['gates'],True),
            first_choice=first_change(a['gates'],b['gates']),
            first_trial_choice=first_change(*tries),
            note_change=b['notes']-a['notes'],
            retry_change=len(b['retries'])-len(a['retries']),
            withdrawal_change=len(b['withdrawals'])-len(a['withdrawals']),
            entry_change=b['entries'].get('ornament',0)-a['entries'].get('ornament',0))
        if 'checks' in a and 'checks' in b:
            comp['check_changes'] = {k:b['checks'].get(k,0)-a['checks'].get(k,0)
                                      for k in ('hard','weak','missing','cadential_gaps','resolutions','verified_bridges')}
        if comp['unchanged']:
            continue
        (n,t,q),(m,u,r) = [keyaudit.decode((path/arm/(name+'.mid')).read_bytes()) for arm in ARMS]
        def timeline(notes):
            return Counter([(a,'on',p,h) for a,b,p,h in notes]+[(b,'off',p,h) for a,b,p,h in notes])
        left,right = timeline(n),timeline(m)
        delta = (left-right)+(right-left)
        comp['bass_match'] = q==r and [(x,p) for x,y,p,h in n if h==0]==[(x,p) for x,y,p,h in m if h==0]
        if delta:
            first = min(delta)[0]
            comp['first_tick'] = first
            comp['first_contact'] = [[z for z in d if z[0]==first] for d in (left-right,right-left)]
            comp['first_contact_s'] = [keyaudit.clock(v)(first)/(q*1.e6) for v in (t,u)]
            comp['tempo_prefix'] = [x for x in t if x[0]<=first]==[x for x in u if x[0]<=first]
            comp['changed_on_off'] = sum(delta.values())
            comp['first_attack'] = min((x for x,k,p,h in delta if k=='on'),default=None)
            prior = load(path/'prior'/(name+'.json'))
            comp['first_midi_slot'] = max(i for i,s in enumerate(prior['structure']) if round(s['t']*q)<=first)
    save(path/'compare.json',result)
    summary = dict(cases=len(result),
        changed=[k for k,v in result.items() if v.get('unchanged') is False],
        prior_exact=sum(v.get('prior_exact',False) for v in result.values()),
        new_failures=[k for k,v in result.items() if v['passed']==[True,False]],
        bass_warnings=[k for k,v in result.items() if v.get('bass_match') is False],
        tempo_warnings=[k for k,v in result.items() if v.get('tempo_prefix') is False])
    for arm,cases_ in rows.items():
        items = list(cases_.values())
        decisions = [g for row in items for g in row.get('gates',())]
        summary[arm] = dict(passed=sum(r['passed'] for r in items),
            failures=[k for k,r in cases_.items() if not r['passed']],
            decisions=Counter(g['head'] for g in decisions),
            eligible_ranks=Counter(r for g in decisions if g['head']==1 for r in g['ranks']),
            retries=sum(len(r.get('retries',[])) for r in items),
            withdrawals=sum(len(r.get('withdrawals',[])) for r in items),
            entries=sum((Counter(r.get('entries',{})) for r in items),Counter()),
            notes=sum(r.get('notes',0) for r in items),
            checks=sum((Counter(r.get('checks',{})) for r in items),Counter()))
    save(path/'summary.json',summary)
    print(path,summary,flush=True)


REPLAY = """
from pathlib import Path
from hashlib import sha256
import sys, json, grips04, priority_runtime, assess10, keyaudit, substitution15
assert not priority_runtime.enabled and priority_runtime.trace is None
assert Path(priority_runtime.__file__).parent==Path.cwd()
priority_runtime.enabled=sys.argv[1]=='priority'
result={}
for name,config in json.load(sys.stdin).items():
    piece=grips04.perform(**config)
    data=assess10.encode(piece)
    assert substitution15.verify(*keyaudit.decode(data),piece['fingering']['assignments'])
    result[name]=sha256(data).hexdigest()
print(json.dumps(result))
"""


def package():
    from concurrent.futures import ThreadPoolExecutor
    with zipfile.ZipFile(ZIP,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for path in sorted(PLAYER.rglob('*')):
            if not path.is_file() or '__pycache__' in path.parts:
                continue
            assert not path.is_symlink() and path.suffix not in ('.wav','.mid','.mp3','.ogg','.flac','.zip','.pdf')
            z.write(path,path.relative_to(PLAYER))
    audit = dict(archive=ZIP.name,sha256=sha256(ZIP.read_bytes()).hexdigest(),arms={})
    with tempfile.TemporaryDirectory(dir=LIVE) as tmp, zipfile.ZipFile(ZIP) as z:
        assert z.testzip() is None
        z.extractall(tmp)
        cmd = [sys.executable,'-B','-E','-s','-c']
        def replay(arm):
            trials = load(LIVE/arm/'results.json')
            trials.update(load(LIVE/'stress'/arm/'results.json'))
            prompts = {k:r['config'] for k,r in trials.items() if 'digest' in r}
            actual = json.loads(subprocess.check_output(cmd+[REPLAY,arm],input=json.dumps(prompts),
                                                        cwd=tmp,text=True))
            assert set(actual)==set(prompts)
            return {k:dict(digest=h,matched=h==trials[k]['digest'],passed=trials[k]['passed'])
                    for k,h in actual.items()}
        with ThreadPoolExecutor(max_workers=2) as pool:
            for arm,result in zip(ARMS,pool.map(replay,ARMS)):
                audit['arms'][arm] = result
                save(LIVE/'replay.json',audit)
                assert all(r['matched'] for r in result.values())
                print('matched',arm,len(result),flush=True)
        demo = (Path(tmp)/'README.md').read_text().split('~~~python')[1].split('~~~')[0]
        subprocess.check_call(cmd+[demo],cwd=tmp)
        audit['demo_digest'] = sha256((Path(tmp)/'example.mid').read_bytes()).hexdigest()
        assert audit['demo_digest']==audit['arms']['priority']['short-122201']['digest']
    save(LIVE/'replay.json',audit)


def controls():
    """Independent safeguards against accidental style and title inference."""
    cmd = """
import json,sys,hashlib
import priority_runtime as r, grips04, assess10, substitution15, keyaudit
prompt=json.load(sys.stdin)
r.enabled=True
def trial(style,**kw):
    r.style=style
    p=grips04.perform(**dict(prompt,**kw))
    midi=assess10.encode(p)
    assert substitution15.verify(*keyaudit.decode(midi),p['fingering']['assignments'])
    assert not assess10.validate(midi,p)['hard']
    gates=[g for v in p['voicelines'] for g in v.get('priority05',[])]
    return dict(sha256=hashlib.sha256(midi).hexdigest(),gates=len(gates),
        styles=sorted({s['site']['style'] for g in gates for s in g['scores']}),
        meter=[s['parts']['meter'] for g in gates for s in g['scores']])
title=trial('unspecified',title='Gavotte')
style=trial('gavotte',title='Gavotte')
assert title['styles']==['unspecified'] and style['styles']==['gavotte']
assert title['meter']!=style['meter']
out=dict(title=title,style=style)
for school in ['couperin','santamaria','diruta']:
    kw=dict(rh_options=dict(school=school))
    r.enabled=False
    a=trial('unspecified',**kw)
    r.enabled=True
    b=trial('gavotte',**kw)
    assert a==b and not a['gates']
    out[school]=a
print(json.dumps(out))
"""
    row = load(LIVE/'priority/results.json')['short-122201']
    with tempfile.TemporaryDirectory(dir=LIVE) as tmp, zipfile.ZipFile(ZIP) as z:
        z.extractall(tmp)
        checks = json.loads(subprocess.check_output([sys.executable,'-B','-E','-s','-c',cmd],
                            input=json.dumps(row['config']),cwd=tmp,text=True))
    assert checks['title']['sha256']==row['digest']
    save(LIVE/'style-controls.json',checks)


if __name__=='__main__':
    task = sys.argv[1]
    if task not in ('all','build','compare','package','controls',*ARMS):
        raise ValueError(task)
    if task in ('all','build'):
        build()
    if task in ARMS:
        run(task,stress='--stress' in sys.argv)
    if task=='all':
        for bundle in ([],['--stress']):
            for arm in ARMS:
                subprocess.check_call([sys.executable,'-B',__file__,arm,*bundle])
    if task in ('all','compare'):
        for path in (LIVE,LIVE/'stress'):
            compare(path)
    if task in ('all','package'):
        package()
    if task in ('all','controls'):
        controls()
