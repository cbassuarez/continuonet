from pathlib import Path
import sys,os,json,hashlib,copy
D=Path(__file__).resolve().parent
ROOT=D.parents[2]
L=ROOT/'local/round047/guard'
OLD=ROOT/'local/round046/player-6c38808a3485'
def read(p):return json.loads(p.read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
def serial(x):return json.loads(json.dumps(x,default=lambda v:v.item()))
def cfg():
    small=dict(text='C3:53*2 E3:6 D3:53 | G2:53*2 C3:53*2',key='C',meter=4,bpm=70,seed=813,
               school='continuo',instrument='harpsichord')
    examples=read(ROOT/'local/round047/contact/planned.json')
    def get(name):return next(x['plain']['config'] for x in examples if x['id']==name)
    return dict(small=(small,2),new=(get('round028-72-11'),11),
                crowded=(read(ROOT/'pretrain/round038/transfer/panel.json')[34]['cfg'],21),
                finger=(get('round039-57-2'),2))
cases=cfg()
def init(path):
    path=Path(path).resolve()
    assert __debug__ and sys.dont_write_bytecode
    assert all(os.environ[o]=='1' for o in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS','OMP_NUM_THREADS'))
    manifest,=path.glob('r0*/manifest.json')
    doc=read(manifest)
    assert doc['sha256']==sha(json.dumps(doc['files'],sort_keys=True).encode())
    for name,h in doc['files'].items():assert sha((path/name).read_bytes())==h
    assert path.name=='player-'+doc['sha256'][:12]
    sys.path.insert(0,str(path))
    os.chdir(path)
    import reader
    assert Path(reader.__file__).parent==path
    return doc['sha256']
def note(n):return tuple(n[k] for k in ('tick','end','pitch','track'))
def verify(rows,tempo):
    import keyaudit,substitution15
    raw=sorted(map(note,rows)),tempo,960
    assert keyaudit.scan(*raw)['passed'] and substitution15.verify(*raw,rows)
def describe(p):
    import reader,keyaudit,mr09
    from r024.ledger24 import fingerprint
    from r029 import join29
    raw=keyaudit.decode(reader.verified24(p))
    assert mr09.verify(p,raw)==p['mr09']['joined']
    rows=p['fingering']['assignments']
    assert raw[0]==sorted(map(note,rows))
    verify(rows,raw[1])
    tr=p['round024']
    p24=tr.get('pince',{})
    missing=[]
    req=join29.sevenths(p,None)
    for i,row in req.items():
        try:join29.complete(p,{i:row},rows)
        except ValueError:missing.append(i)
    return dict(midi=tr['sha256'],hands=fingerprint(rows),tempo=fingerprint(raw[1]),
                status=p24.get('status','plain'),event=p24.get('event'),joins=len(req),missing=missing)
def snapshot(label,player):
    from r024.bank import turn24
    import reader
    own=label=='r046'
    rows={}
    for name,(cfg,event) in cases.items():
        plain=reader.chains(**cfg)
        turned=reader.chains(**cfg,pince=dict(event=event))
        planned=turn24.apply(copy.deepcopy(plain),event=event)
        plain_empty=reader.chains(**cfg,continuation={})
        turned_empty=reader.chains(**cfg,pince=dict(event=event),continuation={})
        rec=rows[name]=dict(plain=describe(plain),expected=describe(planned),public=describe(turned),
                        empty=describe(plain_empty),asked_empty=describe(turned_empty))
        assert rec['plain']==rec['empty']
        print(name,rec['expected']['status'],rec['public']['status'],rec['expected']==rec['public'],rec['public']==rec['asked_empty'],flush=True)
        if not own:
            assert rec['public']==rec['expected']==rec['asked_empty']
            assert rec['plain']==read(D/'r046.json')['cases'][name]['plain']
            for p,q in [(plain,turned),(plain_empty,turned_empty)]:
                isolate(p,q)
                if 'join29' in q['round024']:token(q)
    mixed={}
    cfg,event=cases['small']
    for key,params in dict(study={'study':{'mode':'reference'}},cadence={'study':{'mode':'cadence'}},
          bypass={'anticipate':False},opening={'opening':{}},stroke={'stroke':{}},alternate={'repeat':{}},
          recall={'continuation':{'recall':{'lag':8,'mode':'full','event':2}}},bad_event={'pince':{'event':True}}).items():
        try:t=reader.chains(**dict(cfg,pince=dict(event=event))|params)
        except (ValueError,TypeError) as e:mixed[key]=dict(error=type(e).__name__,reason=str(e)[:120])
        else:mixed[key]=describe(t)
    if not own:assert mixed==read(D/'r046.json')['mixed'],mixed
    return dict(player=player,cases=rows,mixed=mixed)
def isolate(p,q):
    from r024.ledger24 import fingerprint
    from r031 import commit31
    for k in ('structure','counterpoint','voicelines','cadential','bass','trajectory','registration','key','instrument','seed'):
        assert fingerprint(p[k])==fingerprint(q[k]),k
    tr=q['round024']
    log=tr['pince']
    assert log['reference']==p['round024']['sha256']
    old=list(p['fingering']['assignments'])
    now=list(q['fingering']['assignments'])
    if log['status']=='declined':
        assert tr['sha256']==log['reference'] and old==now and p['actions']==q['actions']
        return
    assert log['status']=='explicit'
    commit31.check(log,now)
    d,=[d for d in log['decisions'] if d['event']==log['event']]
    a,x,b=d['notes']
    assert a[2]==b[2] and a[2]-x[2] in (1,2)
    root,=[r for r in old if note(r)==(a[0],b[1],a[2],0)]
    old.remove(root)
    for row,h,f in zip((a,x,b),(0,1,1),log['fingers']):
        r,=[r for r in now if note(r)==(*row,h)]
        assert r['finger']==f and r['hand']=='L'
        now.remove(r)
    assert old==now
def token(p):
    from r024.ledger24 import fingerprint
    from r031 import commit31
    log=p['round024']['join29']
    assert log['source']==p['round024']['sha256']
    t=log['after']
    b=t['body']
    assert fingerprint(b)==t['digest']
    part=b['physical']
    verify(part['rows'],part['tempo'])
    commit31.check(p['round024'].get('pince'),part['rows'],b['starts'][-1])
    return t
if __name__=='__main__':
    key=init(sys.argv[1])
    label='r046' if Path(sys.argv[1]).name==OLD.name else key[:12]
    data=snapshot(label,key)
    (D/(label+'.json')).write_text(json.dumps(data,indent=1)+'\n')
