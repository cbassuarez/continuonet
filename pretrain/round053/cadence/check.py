"""Bounded native replay. No score sources apart from project-written exercises."""
from pathlib import Path
from collections import Counter
from hashlib import sha256
import sys,os,json,gzip
for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS','OMP_NUM_THREADS'):
    os.environ[k]='1'
D=Path(__file__).resolve().parent
PRE=D.parents[1]
ROOT=PRE.parent
PACKAGE=ROOT/'local/round052/player-1b2a8b9c5ff3'
ZIP='d55947013383656b8ec7a313bf415c9368e129406f836074bf081ef2af088cbf'
read=lambda path:json.loads(path.read_bytes())
sha=lambda data:sha256(data).hexdigest()
def start(package,version,archive):
    global reader,keyaudit,substitution15,mr09,ledger24
    assert __debug__ and sys.dont_write_bytecode and sha(package.with_suffix('.zip').read_bytes())==archive
    m=read(package/f'r{version:03}/manifest.json')
    assert sha(json.dumps(m['files'],sort_keys=True).encode())==m['sha256']
    for name,h in m['files'].items():assert sha((package/name).read_bytes())==h
    sys.path.insert(0,str(package))
    os.chdir(package)
    import reader,keyaudit,substitution15,mr09
    from r024 import ledger24
    assert Path(reader.__file__).parent==package and reader.chains is getattr(reader,f'round{version:03}')
    return dict(player=m['sha256'],archive=archive,script=sha(Path(__file__).read_bytes()),plan=sha((D/'PLAN.md').read_bytes()))

def prior312():
    saved=read(PRE/'round024/takes.json')['cases']
    parity=read(PRE/'round052/accepted.json')
    assert parity['passed'] and not parity['direct']['failures'] and parity['player']['archive']==ZIP
    path=ROOT/'local/round024/ledger-player-5ac06f1b0ab5'
    assert sha((path/'index.json').read_bytes())=='8aea4bd8c1f80b7aae9da28cb861707335c7fd1528decbb14214876ae65d53a6'
    bank=read(path/'index.json')['rows']
    report={}
    links=read(ROOT/'local/round052/links.json')
    assert links['checkpoint']==parity['player']['model']
    for name in ('study312','sixth312'):
        row=saved[name]
        present=[r for r in bank if r['sha256']==row['sha256']]
        report[name]=dict(midi=row['sha256'],events=row['events'],contacts=row['contacts'],
                          matches_in_parity=len(present),in_links=name in links['takes'])
        if present:
            data=gzip.decompress((path/(present[0]['ledger']+'.json.gz')).read_bytes())
            assert sha(data)==present[0]['ledger']
            record=json.loads(data)
            assert record['midi']==row['sha256']
            final=record['events'][-1]
            report[name].update(final=final['destination'],kind=final['cadences'][0]['kind'])
    return report

def cases():
    for quality,third in (('major','85n3'),('minor','853')):
        text=f'C3*2 F2:6*2 | Ab2:763*2 G2:{third}*2'
        yield 'seventh-'+quality,dict(text=text,key='Cm',meter=4,passes=1,seed=71102,bpm=76,timing='micro')
        yield 'ground-ordered-'+quality+'-after',dict(text=text,key='Cm',meter='4/4',bpm=76,
            instrument='harpsichord',passes=3,school='continuo',seed=71103,timing='micro',finish='C3*4')
        yield 'flank-'+quality+'-plain',dict(text=f'C3*2 F3 Eb3 | Ab2:763*2 G2:{third}*2',key='Cm',
            seed=71102,bpm=70,school='continuo',instrument='harpsichord',meter=4,continuation={})
    panel=read(PRE/'round038/transfer/panel.json')
    for k in (10,11,14,15):
        cfg=panel[k]['cfg']
        quality='major' if panel[k]['degree']=='V' else 'minor'
        yield 'answer38-'+cfg['instrument']+'-'+quality+'-plain',cfg
    for k,q in ((16,'major'),(17,'minor')):
        yield 'return-r040-g-'+q,panel[k]['cfg']
    yield 'return-r041-g-third',read(PRE/'round040/transfer/panel.json')[7]['cfg']
    for inst in ('harpsichord','organ'):
        for seed in (53001,53002,53003):
            yield f'iv-{inst}-{seed}',dict(text='E3*2 G2:6 | A2:853 B2:85#3*2',key='Em',seed=seed,
                bpm=76,passes=1,meter='3/4',timing='micro',school='continuo',instrument=inst)

def motions(p,raw,doc,i,cm):
    rows,tempo,ppq=raw
    clock=keyaudit.clock(tempo)
    a,b=p['structure'][i-1:i+1]
    t,j,z=[round(960*v) for v in (a['t'],b['t'],b['t']+b['d'])]
    root=7 if cm else 11
    third=b['degrees'][3]
    degree='V' if (third-root)%12==4 else 'v'
    old,new=[tuple(v['voicing']) for v in (a,b)]
    assert ppq==960 and b['b']%12==root and b['event']==i
    assert (a['b']-b['b'])==(1 if cm else -2)
    assert third==((11 if 'n' in b['text'] else 10) if cm else 3)
    expected=((7,0,5),(7,third,2)) if cm else ((9,0,4),(11,3,6))
    f=[]
    def part(x,y,a,bass,pcs):
        if not any(t==x and m==bass and h==0 for t,u,m,h in rows):f.append('bass')
        if sorted(m%12 for m in a)!=sorted(pcs):f.append('score pcs')
        def grip(tick):
            rh=sorted(m for t,u,m,h in rows if h==2 and t<=tick<u)
            low=any(h==0 and m==bass and t<=tick<u for t,u,m,h in rows)
            return low and tuple(rh)==a
        points=sorted({x,y}|{r for t,u,m,h in rows for r in (t,u) if x<r<y})
        ms=sum(clock(v)-clock(u) for u,v in zip(points,points[1:]) if grip(u))/960000
        if ms<=0:f.append('no simultaneous chord')
        return dict(midi=list(a),exact_20=grip(x+(y-x)//5),joint_ms=round(ms,2))
    before=part(t,j,old,a['b'],expected[0])
    after=part(j,z,new,b['b'],expected[1])
    if cm:
        lifted={7:0,0:(-1 if degree=='V' else -2),5:-3}
        if [m+lifted[m%12] for m in old]!=list(new):f.append('directed ranks')
        held=next(m for m in old if m%12==root)
        across=[r for r in rows if r[0]<j<r[1] and r[2]==held and r[3]==2]
        if len(across)!=1:f.append('held seventh')
        def cover(m,l,r):
            return sum(max(0,min(u,r)-max(x,l)) for x,u,k,h in rows if k==m and h==2)
        if any(5*cover(m,t,j)<j-t or 5*cover(m+lifted[m%12],j,z)<z-j for m in old if m!=held):
            f.append('coverage')
        seen={m%12 for x,u,m,h in rows if x<=j+(z-j)//5<u and h==2}
        if third not in seen or {10,11}<=seen:f.append('wrong early third')
    def activity(k,l,r):
        selected=[a for a in doc['contacts'] if a['hand']=='R' and l<=a['start']<r]
        assert all(a['slot']==k for a in selected)
        extra=[a for a in selected if a['kind'] not in ('place','spread','resolution')]
        return dict(fresh=len(selected),ornaments=sorted(set(a['kind'] for a in extra)),
                    moving=[[m for m,t,u in line] for line in p['voicelines'][k].get('voices',[]) if len(line)>1])
    before.update(activity(i-1,t,j))
    after.update(activity(i,j,z))
    e=doc['events'][i]
    event='terminal' if i+1==len(p['structure']) else 'return' if p['structure'][i+1]['cycle']!=b['cycle'] else 'pre-ending'
    return dict(slot=i,context=event,bass=[a['b'],b['b']],degree=degree,approach=before,arrival=after,errors=f,
        ledger=e['destination'],labels=[r['kind'] for r in e['cadences']],
        root_lowest=[old[0]%12==root,new[0]%12==root] if cm else None)

def perform(name,cfg,history):
    try:p=reader.chains(**cfg)
    except ValueError as err:
        return None,dict(declined=str(err)[:250])
    data=reader.verified52(p)
    raw=keyaudit.decode(data)
    notes,tempo,ppq=raw
    assert keyaudit.scan(*raw)['passed'] and substitution15.verify(*raw,p['fingering']['assignments'])
    assert mr09.verify(p,raw)==p['mr09']['joined']
    doc=reader.performance(p)
    assert sorted((d['start'],d['stop'],d['pitch'],d['track']) for d in doc['contacts'])==notes
    assert p['key']==doc['primary']==cfg['key'] and p['seed']==cfg['seed']
    assert all(e['primary']==p['key'] for e in doc['events'])
    h=sha(data)
    assert doc['midi']==h==p['round024']['sha256']
    results=dict(midi=h,prior_match=history[name]==h if name in history else None)
    cm=p['key']=='Cm'
    n=len(cfg['text'].replace('|',' ').split())
    results['targets']=[motions(p,raw,doc,n*k-1,cm) for k in range(1,cfg.get('passes',1)+1)]
    route=p['round024'].get('return40',{}).get('route')
    if route:results['mechanism']='return40'
    elif 'turn45' in p['round024']:
        route=p['round024']['turn45']
        results['mechanism']='turn45'
    if route:results['recovery']={k:route.get(k) for k in ('slot','role','steps','fingers')}
    return p,results

def compare(p,q,slot=None):
    def rows(x):return Counter(ledger24.canonical(r) for r in x['fingering']['assignments'])
    a,b=rows(p),rows(q)
    removed=[json.loads(v) for v in (a-b).elements()]
    added=[json.loads(v) for v in (b-a).elements()]
    out=dict(removed=len(removed),added=len(added),same_trajectory=p['trajectory']==q['trajectory'],
        same_clock=keyaudit.decode(reader.verified52(p))[1:]==keyaudit.decode(reader.verified52(q))[1:],
        same_left=all(n['track']==2 for n in removed+added),same_register=p['registration']==q['registration'])
    if slot is not None:
        s=p['structure'][slot]
        t,z=round(s['t']*960),round((s['t']+s['d'])*960)
        out['outside']=sum(not t<=n['tick']<z for n in removed+added)
        out['earlier']=sum(n['tick']<t for n in removed+added)
    if len(removed)==1 and len(added)==3:
        r=removed[0]
        a,m,b=sorted(added,key=lambda n:n['tick'])
        out['neighbors']=[n['pitch'] for n in (a,m,b)]
        out['fingers']=[n['finger'] for n in (a,m,b)]
        out['exact']=dict(a,end=r['end'])==dict(b,tick=r['tick'],track=r['track'])==r and b['track'] in ((0,1) if r['track']==0 else (2,)) and a['end']<=m['tick']<m['end']<=b['tick']
    return out

def main(package=PACKAGE,dest=D,version=52,archive=ZIP):
    out=start(package,version,archive)
    if version==52:out['metadata312']=prior312()
    records=out['records']={}
    history={}
    for k in (38,40,41):
        for name,v in read(PRE/f'round{k:03}/takes.json')['cases'].items():
            history[name]=v['sha256']
    for name,cfg in cases():
        print(name,flush=True)
        p,base=perform(name,cfg,history)
        records[name]=rec=dict(config=cfg,ordinary=base,answers=[])
        if p is None:continue
        if name.startswith(('seventh','flank')):
            ref=name.replace('seventh','reference').replace('plain','pince')
            opt=dict(study={'mode':'reference'}) if name.startswith('seventh') else dict(pince=dict(event=2))
            q,extra=perform(ref,dict(cfg,**opt),history)
            rec['comparison']=dict(name=ref,**extra)
            if q is not None:rec['comparison'].update(diff=compare(p,q))
        for old in base['targets']:
            i=old['slot']
            ref=name.removesuffix('-plain') if name.startswith('answer38') and i==15 else ''
            q,extra=perform(ref,dict(cfg,answer=i),history)
            if q is None:
                rec['answers'].append(dict(slot=i,**extra))
                continue
            log=q['round024']['answer38']
            diff=compare(p,q,i)
            row=dict(slot=i,reference=log['reference'],status=log['status'],midi=extra['midi'],prior_match=extra['prior_match'],
                same_as_ordinary=extra['midi']==base['midi'],base_matches=log['reference']==base['midi'],diff=diff,
                errors=[k['errors'] for k in extra['targets'] if k['errors']],
                declines=[r['reason'] for r in log['screen']+log['attempts'] if 'reason' in r])
            rec['answers'].append(row)
            print(' ',i,old['errors'],old['arrival']['ornaments'],row['status'],row['base_matches'],diff['outside'],flush=True)
    (dest/'results.json').write_text(json.dumps(out,indent=1)+'\n')
if __name__=='__main__':main()
