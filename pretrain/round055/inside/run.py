"""Same input bank in separate interpreters, with emitted and promised motions."""
from pathlib import Path
from hashlib import sha256
from copy import deepcopy
import json,os,sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from install import LOCAL,ROOT,PLAYER,check,PIN,digest
trials=ROOT/'pretrain/round054/trials/panel.json'
read=lambda f:json.loads(f.read_bytes())
panel=read(trials)
canonical=lambda v:json.dumps(v,sort_keys=True,allow_nan=False,default=lambda x:x.item(),separators=(',',':')).encode()
fp=lambda v:sha256(canonical(v)).hexdigest()

def variant(i,degree,form):
    cfg=panel[i]['jobs']['single'].copy()
    if 'finish' in cfg:
        tail=cfg.pop('finish')
        body=cfg['text']
    else:
        body,tail=[v.strip() for v in cfg['text'].rsplit('|',1)]
    if degree=='v':
        body=body.replace('85#3','853').replace('85n3','853')
    if form=='split':return dict(cfg,text=body,finish=tail)
    if form=='terminal':return dict(cfg,text=body)
    if form=='return':return dict(cfg,text=body,finish=tail,passes=2)
    return dict(cfg,text=body+' | '+tail,passes=2 if form=='double' else 1)

def requests():
    for i,row in enumerate(panel):
        yield 'original',str(i),row['jobs']['single']
    for i in (14,15,4,5,20,21):
        for degree in ('V','v'):
            for form in ('same','split','terminal','return','double'):
                yield form,f'{i}-{degree}',variant(i,degree,form)
    for i in (14,15,4,5):
        for degree in ('V','v'):
            for j in range(1,9):
                cfg=variant(i,degree,'same')
                yield 'sweep',f'{i}-{degree}-{j}',dict(cfg,seed=cfg['seed']+j)
    for i in (14,15,4,5):
        cfg=variant(i,'V','same')
        for key,value in [('pass',dict(study=dict(mode='cadence',landings={6:'pass'}))),
                ('reference',dict(study=dict(mode='reference'))),('skip',dict(anticipate=False)),
                ('plain',dict(ending='plain')),('wave',dict(stroke=dict(mode='wave',event=0,count=2))),
                ('off',dict(continuation={})),('muted',dict(rh_options=dict(omit=[5])))]:
            yield 'control',f'{i}-{key}',dict(cfg,**value)
    for i in (4,5,14,15,20,21):
        for degree in ('V','v'):
            cfg=variant(i,degree,'split')
            preview=' '.join(cfg['text'].replace('|',' ').split()[:2])
            yield 'lead',f'{i}-{degree}',dict(cfg,finish=preview,continuation=dict(keep=7))
            yield 'response',f'{i}-{degree}',dict(cfg,seed=cfg['seed']+37)
    for i in (14,15):
        for mode in ('neighbor','spread','flourish','combined','circle','fan','arc'):
            opt=dict(ending=mode) if mode in ('neighbor','spread','flourish','combined') else dict(stroke=dict(mode=mode,event=0,count=2))
            yield 'explicit',f'{i}-{mode}',dict(variant(i,'V','same'),**opt)

def play(cfg):
    before=fp(cfg)
    try:p=reader.chains(**deepcopy(cfg))
    except ValueError as e:return dict(refused=str(e)[:310]),None
    assert before==fp(cfg)
    data=reader.verified54(p)
    doc=reader.performance(p)
    ns,tempo,ppq=raw=keyaudit.decode(data)
    assert doc['midi']==sha256(data).hexdigest()
    assert ppq==960 and keyaudit.scan(*raw)['passed']
    rows=p['fingering']['assignments']
    assert substitution15.verify(*raw,rows)
    assert mr09.verify(p,raw)==p['mr09']['joined']
    assert not doc['summary']['physical']['missing'] and not doc['summary']['physical']['unresolved_exact']
    assert sorted((r['start'],r['stop'],r['pitch'],r['track']) for r in doc['contacts'])==ns
    tr=p['round024']
    hand=tr.get('join29',{}).get('after')
    token=hand and hand['body']
    if token:assert join29.contact29._valid(token['physical'])
    slots=p['structure']
    targets={b['event']:('V' if (b['degrees'][3]-b['b'])%12==4 else 'v') for a,b in zip(slots,slots[1:])
             if set(a['degrees'])=={7,6,3} and set(b['degrees'])=={8,5,3}}
    checks=policy.inspect(p,targets)
    checks=[r for r in checks if r['family']=='retained-seventh']
    observed={r['slot']:r for r in tr['details'].get('approaches',())}
    sites=[]
    for r in checks:
        j=r['slot']
        z=r['join']
        s=slots[j]
        root=s['degrees'][7]
        key=next(m for m in s['voicing'] if m%12==root)
        contact=next(([n['tick'],n['end'],n['pitch'],n['finger']] for n in rows if n['tick']<z<n['end'] and n['track']==2 and n['pitch']==key),None)
        try:join29.complete(p,{j:r},rows)
        except ValueError as exc:issue=str(exc)
        else:issue=None
        sites.append(dict(slot=j,degree=r['degree'],faults=r['faults'],obligation=issue,
                      marked=observed.get(j,{}).get('clause'),held=contact,start=r['start'],tick=z))
    marks=sorted(m for m in back44.motions(p) if back44.physical(p,m))
    end=sites[0]['start'] if sites else 0
    ground=tr.get('ground28',{})
    effect=tr.get('performance54',{})
    return dict(midi=doc['midi'],contacts=rows,tempo=tempo,lower=fp([n for n in rows if n['track']!=2]),
          prefix=fp([n for n in rows if n['tick']<end]),start=end,
          marks=marks,sites=sites,token=hand and hand['digest'],mode=effect.get('status'),
          earlier=ground.get('start'),repair=ground.get('selected'),rehearsal=tr.get('rehearsal43',{}).get('mode'),
          guard=tr.get('back44',{}).get('directions'),required=sorted(join29.sevenths(p,None)),
          seventh=fp(tr['details'].get('approaches',[])),abc=fp([p[k] for k in ('bass','registration','instrument','seed','meter','key')])),hand

if __name__=='__main__':
    check()
    stem=sys.argv[1]
    path=PLAYER if stem=='old' else LOCAL/stem
    os.chdir(path)
    sys.path.insert(0,str(path))
    import reader,keyaudit,mr09,substitution15
    from r022.cadence import policy
    from r029 import join29
    from r044 import back44
    assert Path(reader.__file__).parent==path
    prior={}
    with (LOCAL/f'{stem}.jsonl').open('wb') as f:
        for j,(name,ident,cfg) in enumerate(requests()):
            key=name+'-'+ident
            if name=='response':
                cfg=dict(cfg,continuation=dict(after=prior[ident]))
            if name=='response' and not prior[ident]:r,h=dict(refused='no lead'),None
            else:r,h=play(cfg)
            if name=='lead':prior[ident]=h
            f.write(canonical(dict(case=key,group=name,request=fp(cfg),**r))+b'\n')
            f.flush()
            if j%10==0 or 'refused' in r or any(s['obligation'] for s in r.get('sites',[])):
                print(j,key,r.get('refused') or [s['faults'] for s in r.get('sites',[])],flush=True)
