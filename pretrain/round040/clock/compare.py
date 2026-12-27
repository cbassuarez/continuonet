"""Compare exact and rounded bounds on sealed generated gestures, without modifying either seal."""
from collections import Counter
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch
import csv,gzip,json,pickle,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import sensitivity as s
from sensitivity import cand,WORK,OUT,HERE,checked,digest,encode
from capture import phase

INSTALLED='8139ecf45b1c957d3fb63e1137bb059f7c16d54a3388805d876af8da4568a019'
TABLE='14d9dc66ef1b700a45752ebb10367ed6a5164fa3da3b73ac9a1d30b676506a4b'
INDEX='ca610b19d9f278d0e9ebf1a61ae56d4e204d6fb264e271aed0642811dca2854c'
UNIT=960000


def normalized(x):
    return json.loads(encode(x))


def identity(r):
    return r['slot'],r['role'],r['source_rank']


def signed(v):
    return 'earlier' if v<0 else 'later' if v>0 else 'exact'


def metrics(base,r,ceil):
    import keyaudit
    i=r['slot']
    row=base['structure'][i]
    start,end=map(lambda v:round(v*960),(row['t'],row['t']+row['d']))
    when=keyaudit.clock(base['clock'])
    rate=when(start+1)-when(start)
    assert (end-start)*rate==when(end)-when(start) and rate>0
    assert not any(start<x<end for x,q in base['clock'])
    ns=base['notes']
    bass,=[v for v in ns if v[0]==start and v[3]==0]
    keep,=[v for v in ns if v[0]<start<v[1] and v[3]==2]
    moving=[v for v in ns if start<=v[0]<end and v[3]==2]
    assert len(moving)==2
    host,=[v for v in moving if v[2]==r['notes'][0][2]]
    other,=[v for v in moving if v!=host]
    joint=max(host[0],other[0])
    early=start+(end-start)//5
    original=r['original']
    notes=r['notes']
    shift=r['shift']
    ticks=lambda ms:(ms*UNIT+rate-1)//rate if ceil else round(ms*UNIT/rate)
    lo=max(early+1,joint+ticks(150))-original[0][2]
    hi=min(host[1]-ticks(100),min(bass[1],other[1],keep[1])-1)-original[-1][1]
    assert lo<=hi and max(lo,min(hi,0))==shift and abs(shift)*4<=end-start
    assert notes[0][0]==host[0] and notes[-1][1]==host[1] and notes[0][1]>early
    assert min(bass[1],keep[1],other[1])>notes[-1][0]
    assert all((j==0 or a==x+shift) and (j+1==len(notes) or b==y+shift)
               and n-m==host[2]-original[0][0] for j,((a,b,n),(m,x,y)) in enumerate(zip(notes,original,strict=True)))
    durations=(when(notes[0][1])-when(joint),when(host[1])-when(notes[-1][0]))
    deficits=[max(0,k*UNIT-v) for k,v in zip((150,100),durations)]
    assert not ceil or not any(deficits)
    return dict(shift=shift,shift_ms=round(shift*rate/UNIT,9),scale=rate,
        settled=durations[0],final=durations[1],settled_ms=round(durations[0]/UNIT,9),
        final_ms=round(durations[1]/UNIT,9),short150=deficits[0],short100=deficits[1],
        length=end-start,release_phase=(notes[0][1]-start)/(end-start),
        return_phase=(notes[-1][0]-start)/(end-start))


def observed(item,ceil):
    """Recover native replay and validation refusal reasons without intercepting any decisions."""
    from r040 import return40 as r
    errors=[]
    def record(name,fn):
        def call(*args,**kw):
            try:return fn(*args,**kw)
            except (r.Decline,ValueError,AssertionError,r.legacy06.Rejected) as exc:
                errors.append([name,str(exc.args[0])[:100] if exc.args else 'native validation'])
                raise
        return call
    before=(r.replay,r.finish,r.motif)
    with ExitStack() as stack:
        if ceil:stack.enter_context(patch.object(r,'motif',s.strict()))
        for name in ('replay','finish'):
            stack.enter_context(patch.object(r,name,record(name,getattr(r,name))))
        result=normalized(cand.measure(item))
    assert before==(r.replay,r.finish,r.motif)
    assert result['status']=='played'
    assert len(errors)+bool(result['tag'])==len(result['return_trace']['tries'])
    return result,errors


def torder(n):
    return n['tick'],n['end'],n['pitch'],n['track']


def compare_sounds(a,b):
    """Verify any delivered change against the complete chronology and assigned keyboard."""
    import keyaudit,substitution15
    for p in (a,b):
        ns,tempo=p['notes'],p['clock']
        assert keyaudit.scan(ns,tempo,960)['passed']
        assert substitution15.verify(ns,tempo,960,p['assignments'])
        assert sorted(tuple(n) for n in ns)==sorted(map(torder,p['assignments']))
    for k in ('clock','score','structure','ground','registration','complete','omit','status'):
        assert a[k]==b[k],k
    assert a['keyboard']==b['keyboard']==a['assigned']==b['assigned']==True
    assert a['return_trace']['ordinary']==b['return_trace']['ordinary']
    x,y=a['tag'],b['tag']
    assert bool(x)==bool(y)
    if x:assert identity(x['route'])==identity(y['route'])
    if a['midi']==b['midi']:
        assert a['actions']==b['actions'] and a['assignments']==b['assignments']
        return None
    assert x and y
    old,new=x['route'],y['route']
    assert {k for k in old if old[k]!=new[k]}=={'shift','notes'}
    dt=new['shift']-old['shift']
    assert abs(dt)==1 and old['steps']==new['steps']
    def others(row,route):
        ns=[tuple(v) for v in row['notes']]
        assignments={torder(n):n for n in row['assignments']}
        seq=[]
        for n in route['notes']:
            k=(*n,2)
            ns.remove(k)
            hand=assignments.pop(k)
            seq.append({a:b for a,b in hand.items() if a not in ('tick','end')})
        return ns,assignments,seq
    assert others(a,old)==others(b,new)
    strokes=len(old['notes'])
    for j,((u,v,m),(t,w,n)) in enumerate(zip(old['notes'],new['notes'],strict=True)):
        assert m==n and t-u==(dt if j else 0) and w-v==(dt if j+1<strokes else 0)
    for j,k in zip(a['actions'],b['actions'],strict=True):
        assert dict(j,on=k['on'],end=k['end'])==k
    return dict(old=a['midi'],strict=b['midi'],ticks=dt,contacts=strokes,
                onsets=strokes-1,releases=strokes-1)


def case(name,item,base,old,new,played,arm_status,sounds=None,errors=None):
    """Any membership or ordering change is logged as a failure of the stable-set hypothesis."""
    assert list(map(identity,old))==list(map(identity,new))
    assert len(set(map(identity,old)))==len(old)
    rows=[]
    attempts=(1+next(j for j,r in enumerate(old) if identity(r)==played) if played else min(2,len(old)))
    for j,(a,b) in enumerate(zip(old,new,strict=True)):
        role=a['role']
        assert {k for k in a if a[k]!=b[k]}<={'shift','notes'}
        one,two=metrics(base,a,False),metrics(base,b,True)
        dt=two['shift']-one['shift']
        assert dt==int(bool(one['short150']))-int(bool(one['short100']))
        assert abs(dt)<=1 and signed(a['shift'])==signed(b['shift'])
        offered=identity(a)==played
        if offered:assert bool(sounds)==bool(dt)
        assert (signed(a['shift'])=='exact')==(signed(b['shift'])=='exact')
        rows.append(dict(file=name,design=item['design'],instrument=item['cfg']['instrument'],degree=item['degree'],
            phase=phase(item,a['slot']),timing=signed(a['shift']),slot=a['slot'],role=role,
            source_rank=a['source_rank'],tried=j<attempts,played=offered,delta_ticks=dt,
            old=one,strict=two))
    return dict(file=name,keyboard=item['cfg']['instrument'],path=arm_status,played=bool(played),
                attempts=attempts,offers=rows,sounds=sounds,declines=errors)


def exposed():
    import keyaudit,assess10
    from r040 import return40 as r
    from r029 import join29
    from r024.ledger24 import fingerprint
    index=json.loads(checked(WORK/'intent/index.json',INDEX))['results']
    installed=json.loads(checked(WORK/'installed.json',INSTALLED))
    reference=list(csv.DictReader(checked(HERE.parent/'intent/fixed.csv',TABLE).decode().splitlines()))
    assert len(index)==len(installed)==384
    out=[]
    strict=s.strict()
    for source,returned in zip(index,installed,strict=True):
        assert (source['panel'],source['index'])==(returned['panel'],returned['index'])
        name=source['path']
        archive=WORK/'intent'/name
        assert name==f"{source['panel']}-{source['index']:02d}.pkl.gz"
        pair=pickle.loads(gzip.decompress(checked(archive,source['digest'])))
        p=pair['final']
        item=dict(cfg=pair['cfg'],design=pair['design'],degree=pair['degree'])
        assert assess10.encode(p)==pair['final_midi'] and digest(pair['final_midi'])==source['final']
        assert digest(assess10.encode(pair['source']))==source['source']
        assert p['round024']['ground28']['source']==source['source']
        if not source['selected'] or 'hand28' in p['round024']:
            assert not returned['changed']
            continue
        join29.complete(p,join29.sevenths(p,None),p['fingering']['assignments'])
        oldlog,newlog=[],[]
        old=normalized([v for g,v in r.proposals(pair['source'],p,oldlog)])
        with patch.object(r,'motif',strict):
            new=normalized([v for g,v in r.proposals(pair['source'],p,newlog)])
        assert oldlog==newlog
        prior=[row for row in reference if row['file']==name]
        assert [(n['slot'],n['role'],n['shift']) for n in old]==[
               tuple(int(v[k]) for k in ('slot','role','shift')) for v in prior]
        if not old:
            assert not new and not returned['changed']
            continue
        played=identity(returned) if returned['changed'] else None
        sounds=errors=None
        if old!=new:
            a,why=observed(item,False)
            b,strictwhy=observed(item,True)
            assert a['midi']==returned['midi'] and fingerprint(a['assignments'])==returned['fingers']
            assert a['return_trace']['offers']==old and b['return_trace']['offers']==new
            assert a['return_trace']['screen']==b['return_trace']['screen']
            assert bool(a['tag'])==bool(played)
            assert why==strictwhy
            errors=why
            sounds=compare_sounds(a,b)
            print(name,'paired',bool(sounds),errors,flush=True)
        ns,tempo,_=keyaudit.decode(pair['final_midi'])
        out.append(case(name,item,dict(notes=ns,clock=tempo,structure=p['structure']),old,new,played,
                        'paired calls' if old!=new else 'identical proposals',sounds,errors))
    assert sum(len(r['offers']) for r in out)==67 and len(out)==59
    assert sum(r['played'] for r in out)==sum(r['changed'] for r in installed)
    return out


def transferred():
    panel,reference=s.transfer()
    base=json.loads(checked(WORK/'transfer/player-4229d35dfbfe.json',cand.REFERENCE))['results']
    rows=[]
    for i,(item,orig,a) in enumerate(zip(panel,base,reference,strict=True)):
        b=json.loads(gzip.decompress((OUT/f'transfer-{i:03d}.json.gz').read_bytes()))
        assert i==a['index']==b['index'] and a['score']==b['score']==orig['score']
        x,y=a['return_trace'],b['return_trace']
        assert x['screen']==y['screen']
        assert x['ordinary']==y['ordinary']==orig['midi']
        assert x['assignments']==y['assignments']==orig['fingers']
        assert list(map(identity,x['tries']))==list(map(identity,y['tries']))
        sounds=compare_sounds(a,b)
        old,new=x['offers'],y['offers']
        played=identity(a['tag']['route']) if a['tag'] else None
        if old==new:assert a==b
        if a['tag']:assert a['tag']['refusals']==b['tag']['refusals']
        errors=None
        if old!=new and len(x['tries'])>bool(a['tag']):
            refreshed,why=observed(item,False)
            strict,strictwhy=observed(item,True)
            assert refreshed['midi']==a['midi'] and strict['midi']==b['midi']
            assert why==strictwhy
            errors=why
        out=case(f'transfer-{i:03d}',item,orig,old,new,played,'strict call',sounds,errors)
        assert out['attempts']==len(x['tries'])
        rows.append(out)
    return rows


if __name__=='__main__':
    s.enter()
    for name,fn in [('exposed',exposed),('transfer',transferred)]:
        rows=fn()
        (OUT/f'{name}.json').write_bytes(encode(rows))
        print(name,len(rows),'changed',sum(bool(r['sounds']) for r in rows),flush=True)
