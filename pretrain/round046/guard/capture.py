"""Frozen panel guard. One process and one sealed reader per execution."""
from contextlib import contextmanager,nullcontext
from copy import deepcopy
from hashlib import sha256
import json,os,sys
from pathlib import Path
from unittest.mock import patch

for name in ('OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[name]='1'
HERE=Path(__file__).resolve().parent
OUT=HERE.parents[2]/'local/round046/guard'
IDS=(10,14,41,44,47,77,120,124)
SHORT=(10,77,120)
PANEL='d1d99753ce5e131353ea96f828b742ea571babd0533f10b7a8990ad28310d90e'
PARENT='84285b9549e36048c94be14ba5810b7a326161519a8fa328bda4c99ffff861e4'
OLD='player-6dd3c984d187'


def sha(data):
    return sha256(data).hexdigest()


def encoded(value):
    return json.dumps(value,sort_keys=True,default=lambda x:x.item(),allow_nan=False).encode()


def freeze(value):
    return json.loads(encoded(value))


def jobs():
    raw=(HERE.parents[1]/'round040/transfer/panel.json').read_bytes()
    assert sha(raw)==PANEL
    return {i:json.loads(raw)[i]['cfg'] for i in IDS}


def install(number=45):
    assert __debug__ and sys.dont_write_bytecode
    spec={'player':OLD,'archive':PARENT} if number==45 else json.loads((HERE/'seal.json').read_bytes())
    home=HERE.parents[2]/f'local/round0{number}'/spec['player']
    assert sha(home.with_suffix('.zip').read_bytes())==spec['archive']
    doc=json.loads((home/f'r0{number}/manifest.json').read_bytes())
    assert doc['sha256']==sha(encoded(doc['files'])) and 'player-'+doc['sha256'][:12]==home.name
    for name,pin in doc['files'].items():
        assert sha((home/name).read_bytes())==pin
    os.chdir(home)
    sys.path.insert(0,str(home))
    import reader
    assert Path(reader.__file__).parent==home
    return home.name


def clean():
    from r045 import turn45
    from r043 import rehearse43
    from r044 import back44
    from r042 import memory42
    from r031 import commit31
    from r036 import prepare36
    assert turn45._source.get() is None and not rehearse43.fresh() and back44._active.get() is None
    assert memory42._active.get() is None and commit31._window.get()==(None,None)
    assert not prepare36._stream.get()
    if 'r046.lead46' in sys.modules:
        from r046 import lead46
        assert not lead46._retry.get()
    import voice11,voice15,keybed,play,grips04
    return (voice11.Player.prepare,voice15.Player.prepare,voice15.Player.finger,
            keybed.Bed.commit,play.perform,grips04.choose)


def call(cfg,**options):
    import reader
    before=clean()
    request=deepcopy(dict(cfg,**options))
    prior=deepcopy(request)
    try:
        return reader.chains(**request)
    finally:
        assert request==prior and clean()==before


def verify(rows,tempo):
    import keyaudit,substitution15
    notes=sorted((r['tick'],r['end'],r['pitch'],r['track']) for r in rows)
    assert keyaudit.scan(notes,tempo,960)['passed'] and substitution15.verify(notes,tempo,960,rows)
    return notes


def snapshot(p):
    import reader,keyaudit,mr09
    trace=p['round024']
    raw=reader.verified45(p)
    assert sha(raw)==trace['sha256']
    notes,tempo,ppq=keyaudit.decode(raw)
    rows=p['fingering']['assignments']
    assert ppq==960 and notes==verify(rows,tempo)
    assert notes==sorted((round(n['on']*960),round(n['end']*960),n['m'],
                     0 if n['bass'] else 2 if n['hand']=='R' else 1) for n in p['actions'])
    assert mr09.verify(p,(notes,tempo,ppq))==p['mr09']['joined']
    assert not p['counterpoint']['unprepared'] and not p['counterpoint']['parallels']
    compact=('slot','prior','action','keys','rank','strikes','voices','reserved28','reserved29')
    return freeze(dict(midi=sha(raw),rows=rows,tempo=tempo,score=p['structure'],
        marks=p['cadential']['cadences'],omit=trace['omit'],
        right=[{key:g[key] for key in compact if key in g} for g in p['voicelines']],
        actions=p['actions'],rehearsal=trace.get('rehearsal43'),back=trace.get('back44'),
        state=trace.get('join29'),turn=trace.get('turn45'),
        setup={k:p.get(k) for k in ('key','bass','instrument','seed','meter','registration')}))


def complete(cfg):
    from r029 import join29
    original=join29.sevenths
    first=[]
    def observe(p,*args,**kw):
        if not first:
            first.append(snapshot(p))
        return original(p,*args,**kw)
    with patch.object(join29,'sevenths',observe):
        whole=snapshot(call(cfg))
    assert first
    return dict(first=first[0],whole=whole)


def upper_rest(p):
    import reader,keyaudit
    notes,tempo,_=keyaudit.decode(reader.verified45(p))
    time=keyaudit.clock(tempo)
    edge=round(960*p['bass'][1][1])
    for a,b,m,h in notes:
        if h==2:a=max(a,edge)
        if a<b:yield m,time(a)/960000000,time(b)/960000000,h


def checkpoint(cfg,**kw):
    import reader
    try:
        p=call(cfg,**kw)
    except reader.NoReading as exc:
        return dict(refused=str(exc.args[0]))
    row=snapshot(p)
    hand=row['state']
    if hand:
        from r024.ledger24 import fingerprint
        body=hand['after']['body']
        assert fingerprint(body)==hand['after']['digest']
        committed=body['physical']
        verify(committed['rows'],committed['tempo'])
        if kw.get('projection'):
            edge=round(960*p['bass'][1][1])
            assert not any(n['track']==2 and n['tick']<edge for n in committed['rows'])
    return row


def controls(cfg):
    cases={}
    cases['study']=checkpoint(cfg,study={'mode':'cadence'})
    cases['projection']=checkpoint(cfg,continuation={},projection=upper_rest)
    keep=checkpoint(cfg,continuation={'keep':1})
    cases['cut']=keep
    if 'state' in keep:
        token=keep['state']['after']
        assert token['body']['closed'] is False
        cases['after']=checkpoint(cfg,continuation={'after':token})
    return cases


@contextmanager
def observing():
    from r046 import lead46 as lead
    current=[]
    logs=[]
    earlier,shorter,retry=lead._lead,lead.short,lead.retry
    def pivot(e,j,protect,targets):
        old=e.path[j] if j+1 in targets else None
        earlier(e,j,protect,targets)
        if old is not None and e.path[j]!=old:
            assert sorted(n%12 for n in old)==sorted(n%12 for n in e.path[j])
            current[-1]['pivot'].append([j,old,e.path[j]])
    def third(base,e,i,row):
        was=set(e.enter[i+1])
        shorter(base,e,i,row)
        if was!=e.enter[i+1]:
            m,=e.enter[i+1]-was
            assert e.sl[i+1].d==.5 and m%12==e.sl[i+1].degrees[3]
            current[-1]['third'].append([i+1,m])
    @contextmanager
    def observe():
        with retry():
            assert lead._retry.get()
            item={'pivot':[],'third':[]}
            current.append(item)
            logs.append(item)
            try:yield
            finally:current.pop()
    with patch.object(lead,'_lead',pivot),patch.object(lead,'short',third),patch.object(lead,'retry',observe):
        yield logs


def save(number):
    player=install(number)
    OUT.mkdir(parents=True,exist_ok=True)
    folder=OUT/player
    folder.mkdir(exist_ok=True)
    for i,cfg in jobs().items():
        path=folder/f'{i}.json'
        print(player,i,'begin',flush=True)
        with observing() if number==46 else nullcontext() as trace:
            out=complete(cfg)
            if trace is not None:out['attempts']=deepcopy(trace)
            out['empty']=checkpoint(cfg,continuation={})
            if trace is not None:assert trace==out['attempts']*2
        if i in SHORT:
            with observing() if number==46 else nullcontext() as trace:
                out['controls']=controls(cfg)
                assert not trace
        data=encoded(out)
        if path.exists():assert path.read_bytes()==data
        else:path.write_bytes(data)
        print(player,i,out['whole']['midi'][:12],out['empty'].get('midi','refused')[:12],
              [k for k,v in out.get('controls',{}).items() if 'refused' in v],flush=True)


if __name__=='__main__':
    version=int(sys.argv[1])
    assert version in (45,46)
    save(version)
