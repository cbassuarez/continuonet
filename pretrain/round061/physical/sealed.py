"""Verify all complete schedules from both releases and the explicit-off arm."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from capture61 import *
from common import Counter,save
PARENT=c.ZIP
init61()
import reader
from r024 import ledger24
from r024.strokes import strokes24 as st
from r029 import join29
from r044 import back44
from r055 import guard55
from r058 import order58
fp=ledger24.fingerprint
def load(k,suffix):return pickle.loads(gzip.decompress((LOC/(k+suffix)).read_bytes()))
def handrows(p):return p['fingering']['assignments']
def analyze(p):
    raw=reader.verified61(p)
    if 'strokes24' in p:
        assert st.verify(p)==raw
    doc=reader.performance(p)
    notes,tempo,ppq=dec=st.keyaudit.decode(raw)
    h=handrows(p)
    assert ppq==960 and st.keyaudit.scan(*dec)['passed']
    assert st.substitution15.verify(*dec,h)
    assert notes==sorted((r['tick'],r['end'],r['pitch'],r['track'])for r in h)
    assert notes==sorted((r['start'],r['stop'],r['pitch'],r['track'])for r in doc['contacts'])
    assert not doc['summary']['physical']['missing']
    req=join29.sevenths(p,None)
    join29.complete(p,req,h)
    joins=[[i,*[x for x in guard55.coverage(p,i)]]for i in sorted(req)]
    marked={m for m in back44.motions(p) if back44.physical(p,m)}
    binds={(round(p['structure'][i]['t']*960),v['prior'][-1])for i,v in enumerate(p['voicelines'])if v.get('prior')}
    binds&={(r['tick'],r['pitch']) for r in h if r['track']==2}
    return dict(midi=digest(raw),hands=fp(h),ledger=fp(doc),evidence=p['round024']['evidence'],n=len(h),
                anchors=fp(dict(tempo=tempo,structure=p['structure'],registration=p['registration'],bass=p['bass'],
                                length=p['length'],trajectory=p['trajectory'],temperament=p['temperament'])),
                joins=joins,marks=sorted(marked),binds=sorted(binds),transfers=sum('transfer'in r for r in h))
def same(a,b):
    assert {k:v for k,v in a.items()if k!='evidence'}=={k:v for k,v in b.items()if k!='evidence'}
def short(a):
    return {k:a[k] for k in ('midi','hands','ledger','evidence','n')}
def check_arrival(previous,p):
    log=p['round024']['arrival61']
    assert log['source']==previous['round024']['sha256']
    expected=deepcopy(handrows(previous))
    for t,m,track,a,b in log['changes']:
        row,=[r for r in expected if (r['tick'],r['pitch'],r['track'],r['end'])==(t,m,track,a)]
        assert 'transfer' not in row and a<b
        row['end']=b
    assert expected==handrows(p)
    slot=log['slot']
    assert guard55.coverage(previous,slot)==log['before']
    assert guard55.coverage(p,slot)==log['after']
    assert min(log['before'])<80*join29.MS<=min(log['after'])
    guard55.support(previous,p,None)
    return dict(slot=slot,changes=log['changes'])
def controls(p,q):
    log=q['strokes24']
    assert log['reference']==p['round024']['sha256'] and log['source_evidence']==p['round024']['evidence']
    if not log['applied']:return 'declined'
    change=log['change']
    i=change['slot']
    s=p['structure'][i]
    lo,hi=round(s['t']*960),round((s['t']+s['d'])*960)
    def active(x):return [r for r in handrows(x)if r['track']==2 and lo<=r['tick']<hi]
    def other(x):return sorted(ledger24.canonical(r) for r in handrows(x)if not(r['track']==2 and lo<=r['tick']<hi))
    assert other(p)==other(q)
    def subset(x):
        return sorted(ledger24.canonical(n)for n in x['actions']if n['i']!=i or n['hand']=='L')
    assert subset(p)==subset(q)
    old,new=active(p),active(q)
    assert {r['pitch']for r in old}=={r['pitch']for r in new}
    assert len(new)>len(old)
    for r in old:
        hits=[n for n in new if n['pitch']==r['pitch']]
        assert max(n['end']for n in hits)==r['end']
        if 'reduced61'in change:
            if len(hits)==1:assert r==hits[0]
            else:
                assert 'transfer'not in r
                assert all(dict(n,tick=r['tick'],end=r['end'])==r for n in hits)
                assert all(n['tick']>=lo and n['end']<=hi for n in hits)
    if 'reduced61'not in change:return 'full'
    shape=change['reduced61']
    w,h=shape['width'],shape['turns']
    assert len(new)-len(old)==w*(h-1)
    assert min(change['observed']['moving_lifts_ms'])>=70
    return f'{w}x{h}'
def check(k):
    a,b=load(k,'.pkl.gz')
    proto,_=load(k,'.return.gz')
    res=load(k,'.sealed.gz')
    p,q,off=[res[m]for m in ('ordinary','alternate','off')]
    assert all(x['round024']['model']=='R060'for x in (a,b,proto))
    assert all(x['round024']['model']=='R061'for x in res.values())
    A,B,T,P,Q,O=map(analyze,(a,b,proto,p,q,off))
    same(P,O)
    assert off['strokes24']['status']=='off' and not off['strokes24']['applied']
    src=order58.completed(p)
    assert off['strokes24']['source_evidence']==src['round024']['evidence']
    assert len({x['anchors']for x in (A,B,T,P,Q,O)})==1
    for x in (B,T,P,Q,O):
        assert set(A['marks'])<=set(x['marks']) and set(A['binds'])<=set(x['binds'])
    assert A['joins']==B['joins']==T['joins']
    assert P['joins']==Q['joins']==O['joins']
    arrival=None
    if A['midi']==P['midi']:same(A,P)
    else:arrival=check_arrival(a,p)
    def transfers(x):
        return sorted(ledger24.canonical(r) for r in handrows(x) if 'transfer' in r)
    assert all(transfers(a)==transfers(x) for x in (b,proto,p,q,off))
    kind=controls(src,q)
    if kind=='declined':same(P,Q)
    if arrival is None:same(T,Q)
    assert b['strokes24']['applied']==int(kind=='full')
    if kind=='full' and arrival is None:same(B,Q)
    guard55.support(a,p,None)
    return dict(id=k,route=kind,arrival=arrival,r060=short(A),alternate60=short(B),r061=short(P),alternate61=short(Q),
                off=short(O),same_prototype=(T['ledger']==Q['ledger']),bindings=len(A['binds']),motions=len(A['marks']),
                length=p['length'],timing=P['anchors'],transfers=P['transfers'],
                support_before=A['joins'],support_after=P['joins'])
def summarize(rows):
    def enough(key):
        return sum(min(a,b)>=80*join29.MS for r in rows for i,a,b in r[key])
    return dict(n=len(rows),off_equal=len(rows),routes=Counter(r['route']for r in rows),
                arrivals=[r['id']for r in rows if r['arrival']],prototype_diff=[r['id']for r in rows if not r['same_prototype']],
                joins=sum(len(r['support_before'])for r in rows),enough_before=enough('support_before'),
                enough_after=enough('support_after'),**{k:sum(r[k]for r in rows)for k in ('motions','bindings','transfers')})
if __name__=='__main__':
    rows=[]
    for held in (True,False):
        for k,*_ in cases(held):
            if '--partial' in sys.argv and not (LOC/(k+'.sealed.gz')).exists():continue
            print(k,flush=True)
            rows.append(check(k))
    totals=summarize(rows)
    print(totals)
    if '--partial'not in sys.argv:
        assert len(rows)==68
        save(D/'sealed.json',dict(parent=PARENT,archive=PIN,runtime=RUNTIME,coverage_units='1/960000 ms',
                                  summary=totals,results=rows))
