"""Guard the installed reader via exposed requests. All calls are serial."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import json
import os
import sys
for key in ('VECLIB_MAXIMUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):
    os.environ[key]='1'
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OUT=ROOT/'local/round045/guard'
sys.path.insert(0,str(HERE))
import audit

PARENT='15caaca97244f158b611135b8696e0b0d29934012b5eef3ea75dd7070da0b1b9'


def pack(x):
    return json.dumps(x,sort_keys=True,default=lambda v:v.item(),allow_nan=False).encode()


def sha(data):
    return sha256(data).hexdigest()


def freeze(x):
    return json.loads(pack(x))


def enter(number,spec):
    name='player-c54b40fc27ad' if number==44 else spec['player']
    player=ROOT/'local'/f'round0{number}'/name
    expected=PARENT if number==44 else spec['archive']
    assert sha(player.with_suffix('.zip').read_bytes())==expected
    m=json.loads((player/f'r0{number}'/'manifest.json').read_bytes())
    assert name=='player-'+m['sha256'][:12] and sha(pack(m['files']))==m['sha256']
    for file,pin in m['files'].items():
        assert sha((player/file).read_bytes())==pin
    sys.path.insert(0,str(player))
    os.chdir(player)
    import reader
    assert Path(reader.__file__).parent==player
    return m['sha256']


def hooks():
    import voice11,voice15,keybed,play,grips04
    return (voice11.Player.prepare,voice15.Player.prepare,voice15.Player.finger,
            keybed.Bed.commit,play.perform,grips04.choose)


def reset():
    from r040 import return40
    from r042 import memory42
    from r043 import rehearse43
    from r044 import back44
    from r031 import commit31
    from r036 import prepare36
    assert return40._gesture.get() is None and memory42._active.get() is None
    assert not rehearse43.fresh() and back44._active.get() is None
    assert commit31._window.get()==(None,None) and not prepare36._stream.get()
    if 'r045.turn45' in sys.modules:
        from r045 import turn45
        assert turn45._source.get() is None


def call(cfg,**extra):
    import reader
    reset()
    original=hooks()
    request=deepcopy(dict(cfg,**extra))
    clean=deepcopy(request)
    try:
        return reader.chains(**request)
    finally:
        reset()
        assert hooks()==original and request==clean


def snapshot(p,active=False):
    import reader,keyaudit,substitution15,mr09
    raw=reader.verified24(p)
    trace=p['round024']
    assert sha(raw)==trace['sha256']
    notes,tempo,ppq=keyaudit.decode(raw)
    rows=p['fingering']['assignments']
    assert ppq==960 and sorted(map(audit.contact,rows))==notes
    assert keyaudit.scan(notes,tempo,ppq)['passed'] and substitution15.verify(notes,tempo,ppq,rows)
    assert mr09.verify(p,(notes,tempo,ppq))==p['mr09']['joined']
    assert sorted(map(audit.action,p['actions']))==notes
    from instrument import render
    assert p['temperament']==render.tuning(row[2] for row in notes)
    ledger=reader.performance(p)
    assert ledger['midi']==sha(raw)
    if active:
        assert trace['model']=='R045' and reader.verified45(p)==raw
        assert 'turn45' in trace and not ledger['summary']['physical']['unresolved_exact']
    return freeze(dict(midi=sha(raw),rows=rows,notes=notes,tempo=tempo,
        structure=p['structure'],omit=trace['omit'],labels=ledger['contacts'] if active else [],
        actions=p['actions'],voices=p['voicelines'],cadential=p['cadential'],counterpoint=p['counterpoint'],
        header={k:p.get(k) for k in ('seed','key','meter','time_signature','bass','registration',
                                    'instrument','expanded')},
        turn=trace.get('turn45')))


def controls(cfg):
    import reader
    out={}
    def run(name,**opts):
        try:
            p=call(cfg,**opts)
        except reader.NoReading as exc:
            out[name]=dict(refused=str(exc.args[0]))
            return
        assert 'turn45' not in p['round024']
        data=snapshot(p)
        j=p['round024'].get('join29')
        token=j and j['after']
        out[name]=dict(midi=data['midi'],fingers=sha(pack(data['rows'])),
                      score=sha(pack(data['structure'])),state=token and token['digest'])
        return token
    run('study',study={'mode':'cadence'})
    token=run('keep',continuation={'keep':1})
    if token:
        run('after',continuation={'after':token})
    return out


def parent(cfg):
    import assess10,keyaudit
    from r028 import ground28
    from r029 import join29
    ground=ground28.plan
    required=join29.sevenths
    drafts={}
    def record(p):
        raw=assess10.encode(p)
        code=sha(raw)
        if code not in drafts:
            trace=p.get('round024',p.get('round022',{}))
            assert code==trace['sha256']
            notes,tempo,_=keyaudit.decode(raw)
            assert sorted(map(audit.action,p['actions']))==notes
            drafts[code]=freeze(dict(midi=code,notes=notes,tempo=tempo,actions=p['actions'],
                               structure=p['structure'],voices=p['voicelines']))
    def early(p,*a,**kw):
        record(p)
        return ground(p,*a,**kw)
    def whole(p,*a,**kw):
        record(p)
        return required(p,*a,**kw)
    with patch.object(ground28,'plan',early),patch.object(join29,'sevenths',whole):
        baseline=snapshot(call(cfg))
    return dict(baseline=baseline,drafts=drafts,controls=controls(cfg))


def tamper(p,baseline,draft,current):
    import reader
    ids=[]
    def reject(label,q):
        try:reader.verified45(q)
        except ValueError:ids.append(label)
        else:raise AssertionError('unbound '+label)
    for name in ('draft','shift','choice','original','fingers','notes'):
        q=deepcopy(p)
        v=q['round024']['turn45']
        v[name]=None
        reject(name,q)
    for field in ('fingering','voicelines'):
        q=deepcopy(p)
        if field=='fingering':
            row=q[field]['assignments'][0]
            row['finger']=row['finger']%5+1
        else:
            row=q[field][current['turn']['slot']]
            row['heard41']=None
        reject(field,q)
    # The independent checker must also detect plausible errors without
    # consulting reader verification or any stamp.
    for label in ('source','shift','finger','tempo','role','width'):
        d=deepcopy(draft)
        q=deepcopy(current)
        tr=q['turn']
        if label=='source':d['voices'][tr['slot']]['strikes'][tr['source_rank']][tr['position']][0]+=1
        if label=='shift':tr['shift']+=1
        if label=='finger':q['rows'][0]['finger']=q['rows'][0]['finger']%5+1
        if label=='tempo':q['tempo'][0][1]+=1
        if label=='role':tr['role']=8
        if label=='width':tr['notes'][1][1]+=1
        try:audit.verify(baseline,d,q)
        except AssertionError:ids.append('audit '+label)
        else:raise AssertionError('unnoticed '+label)
    assert reader.verified45(p)
    return ids


def isolation(cfg,base,ordinary):
    from r045 import turn45
    interruptions=[]
    class Stop(BaseException):pass
    def cancel(plan,g,route,rows):
        interruptions.append(g.slot)
        raise Stop()
    with patch.object(turn45,'revision',cancel):
        try:call(cfg)
        except Stop:pass
        else:raise AssertionError('missing interruption')
    assert len(interruptions)==1
    reset()
    failures=[]
    def decline(*a):
        failures.append(a[2].slot)
        raise turn45.Decline('test blocked the response')
    with patch.object(turn45,'verify',decline):
        fallback=snapshot(call(cfg))
    assert 1<=len(failures)<=2 and fallback==base
    again=snapshot(call(cfg),True)
    assert again==ordinary
    return dict(cancelled=interruptions,refused=failures,fallback=base['midi'],rerun=again['midi'])


def run(case,base):
    cfg=case['cfg']
    p=call(cfg)
    ordinary=snapshot(p,True)
    log=ordinary['turn']
    draft=base['drafts'][log['draft']]
    result=audit.verify(base['baseline'],draft,ordinary)
    live=call(cfg,continuation={})
    carried=snapshot(live,True)
    assert carried==ordinary
    j=live['round024']['join29']
    body=j['after']['body']
    assert body['closed'] and body['starts']==[0] and j['edits']==j['pause_ms']==0
    assert body['physical']['rows']==ordinary['rows']
    assert body['physical']['tempo']==ordinary['tempo']
    result['transport']=j['after']['digest']
    result['mutations']=tamper(p,base['baseline'],draft,ordinary)
    result['isolation']=isolation(cfg,base['baseline'],ordinary)
    result['controls']=controls(cfg)
    assert result['controls']==base['controls']
    return result


def main():
    assert __debug__ and sys.dont_write_bytecode
    spec=json.loads((HERE/'fixtures.json').read_bytes())
    cases=spec['examples']
    assert len(cases)==3
    candidate=len(sys.argv)>1
    seal=enter(45 if candidate else 44,spec)
    OUT.mkdir(parents=True,exist_ok=True)
    data={}
    for item in cases:
        name=item['name']
        fn=OUT/(name+'.json')
        print(seal[:12],name,flush=True)
        if candidate:
            data[name]=run(item,json.loads(fn.read_bytes()))
        else:
            fn.write_bytes(pack(parent(item['cfg'])))
    if not candidate:
        os.execv(sys.executable,[sys.executable,'-IB',str(HERE/'check.py'),'check'])
    report=dict(seal=seal,parent=PARENT,tests={f:sha((HERE/f).read_bytes())
        for f in ('fixtures.json','check.py','audit.py','PLAN.md')},results=data)
    (HERE/(seal[:12]+'.json')).write_text(json.dumps(report,indent=1,allow_nan=False)+'\n')
    print('verified',list(data))


if __name__=='__main__':
    main()
