"""Compare sealed captures without importing either solver or using its harmony checks."""
from collections import Counter
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import capture as c

HERE=c.HERE
NEW=json.loads((HERE/'seal.json').read_bytes())['player']


def load(i,player):
    return json.loads((c.OUT/player/f'{i}.json').read_bytes())


def notes(p,h=2):
    return [(n['tick'],n['end'],n['pitch']) for n in p['rows'] if n['track']==h]


def groups(p):
    by={}
    for i,line in enumerate(p['right']):
        assert i==line['slot']
        for r,attacks in enumerate(line['strikes']):
            by[i,r]=[(a,b,m) for m,a,b in attacks]
    # Rank rows end at slot boundaries. Physical keys may continue across them.
    assert Counter((a,m) for v in by.values() for a,b,m in v)==Counter((a,m) for a,b,m in notes(p))
    return by


def bind(p):
    promises=[]
    for i,line in enumerate(p['right']):
        prior=line.get('prior')
        prev=p['right'][i-1] if i else {}
        assert bool(prior)==(prev.get('action')=='bind')
        if not prior:continue
        r,m=prior
        assert [r,m]==[prev['rank'],prev['keys'][-1]]
        t=round(960*p['score'][i]['t'])
        grip=p['score'][i]['voicing']
        actual=[(a,b) for a,b,key in notes(p) if a==t and key==m]
        fresh=len(actual)==1 and any(k==m and a==t for k,a,b in line['strikes'][r])
        promises.append(dict(slot=i,rank=r,key=m,assigned=grip[r],fresh=fresh))
    assert p['right'][-1]['action']!='bind'
    return promises


def faults(p):
    return [v for v in bind(p) if not v['fresh'] or v['key']!=v['assigned']]


def directions(p):
    observed=set()
    for cadence in p['marks']:
        i,j=cadence['approach'],cadence['arrival']
        t=round(960*p['score'][j]['t'])
        for tag,r,m,n in cadence['motions']:
            pitches=[p['score'][k]['voicing'][r] for k in (i,j)]
            assert pitches==[m,n]
            if (any(b==t and k==m for a,b,k in notes(p)) and
                any(a==t and k==n for a,b,k in notes(p))):
                observed.add((i,j,tag,r,m,n))
    return observed


def elapsed(p,x,y):
    # Exact integer clock numerator, rounded to microseconds for reporting only.
    return round(sum(max(0,min(y,b)-max(x,a))*mpb for (a,mpb),(b,_) in
                 zip(p['tempo'],p['tempo'][1:]+[[y,0]]))/960000,3)


def seventh(p):
    out={}
    right=notes(p)
    for i,(s,g) in enumerate(zip(p['score'],p['score'][1:])):
        if set(s['degrees'])!={'7','6','3'}:continue
        assert set(g['degrees'])=={'8','5','3'}
        root=g['b']%12
        assert s['b']==g['b']+1 and s['degrees']['7']==root
        third=(g['degrees']['3']-root)%12
        assert third in (3,4)
        x,t,z=(round(960*u) for u in (s['t'],g['t'],g['t']+g['d']))
        assert all(any(a==tick and k==m for a,b,k in notes(p,0))
                   for tick,m in [(x,s['b']),(t,g['b'])])
        def cov(m,u,v):
            return sum(max(0,min(b,v)-max(a,u)) for a,b,k in right if k==m)
        changes={0:0,5:third-5,10:-3}
        assert {(m-root)%12 for m in s['voicing']}==set(changes)
        movement=all(n-m==changes[(m-root)%12] for m,n in
                     zip(s['voicing'],g['voicing'],strict=True))
        coverage=all(5*cov(m,x,t)>=t-x and 5*cov(m+changes[(m-root)%12],t,z)>=z-t
                     for m in s['voicing'] if m%12!=root)
        key,=[m for m in s['voicing'] if m%12==root]
        tied=sum(a<t<b for a,b,k in right if k==key)==1
        probe=t+(z-t)//5
        active={(k-root)%12 for a,b,k in right if a<=probe<b}
        clear=third in active and 7-third not in active
        onsets=[a for a,b,k in right if (k-root)%12==third and t<=a<z]
        tests=dict(motion=movement,coverage=coverage,tie=tied,probe=clear)
        out[i]=dict(faults=[k for k,v in tests.items() if not v],quality='V' if third==4 else 'v',
                    third_ms=elapsed(p,t,min(onsets)) if onsets else None,probe_ms=elapsed(p,t,probe))
    return out


def lower(p):
    return [n for n in p['rows'] if n['track']!=2]


def cost(p):
    ornaments=[n for n in p['actions'] if n['hand']=='R'
               and n['kind'] not in ('place','spread','resolution')]
    gs=groups(p)
    rich=[v for v in gs.values() if len(v)>=3 and len({m for _,_,m in v})>=2]
    return [len(notes(p)),len(ornaments),len(rich),len(bind(p))]


def common(p,q):
    assert p['setup']==q['setup']
    def shape(a):
        return [{k:v for k,v in s.items() if k!='voicing'} for s in a['score']]
    assert shape(p)==shape(q)
    return [p['tempo']==q['tempo'],lower(p)==lower(q)]


def lower_cost(i,p,q):
    a,b=lower(p),lower(q)
    if i!=120:
        assert a==b and p['tempo']==q['tempo']
        return
    pair,=[(x,y) for x,y in zip(a,b,strict=True) if x!=y]
    old,new=pair
    assert (old['tick'],old['pitch'],old['finger'],old['end'])==(18720,50,1,19176)
    assert dict(old,end=19188)==new
    assert [u for (u,t),(v,w) in zip(p['tempo'],q['tempo'],strict=True)
            if (u,t)!=(v,w)]==[17280,18720,19200]


def controls(a,b):
    assert a==b
    child=b['after']
    token=b['cut']['state']['after']
    assert not token['body']['closed']
    if 'state' in child:
        assert child['state']['before']==token['digest']
        assert child['state']['resolved']==token['body']['owed']
    return {k:'refused' if 'refused' in v else 'passed' for k,v in b.items()}


def compare(i):
    old,new=load(i,c.OLD),load(i,NEW)
    first,p,q=new['first'],old['whole'],new['whole']
    assert first==old['first']
    ctrl=controls(old['controls'],new['controls']) if i in c.SHORT else None
    assert ('refused' in old['empty'])==(i<120)
    empty=new['empty'].copy()
    state=empty.pop('state')
    assert dict(empty,state=None)==q
    body=state['after']['body']
    assert body['closed'] and body['starts']==[0] and not body['owed']
    assert not state['pause_ms'] and not state['edits']
    assert all(body['physical'][k]==q[k] for k in ('tempo','rows'))
    r=q['rehearsal']
    assert r['reference']==first['midi'] and r['mode']!='unresolved'
    assert common(first,q)==[r['clock'],r['lower']]
    assert not r['pinned'] or (r['clock'] and r['lower'])
    lower_cost(i,p,q)
    assert directions(first)<=directions(q) and directions(p)<=directions(q)
    assert not faults(q)
    orig,final=seventh(p),seventh(q)
    assert list(orig)==list(final)==r['slots']
    assert not any(row['faults'] for row in final.values())
    assert bool(new['attempts'])==bool(r.get('lead46'))
    pivots,thirds=[],[]
    if new['attempts']:
        path=new['attempts'][-1]
        for j,before,after in path['pivot']:
            assert j+1 in final and after==q['score'][j]['voicing']
            if j not in pivots:pivots.append(j)
        for j,m in path['third']:
            assert j-1 in final and final[j-1]['third_ms']==0
            assert any(a==round(960*q['score'][j]['t']) and pitch==m for a,b,pitch in notes(q))
            if j not in thirds:thirds.append(j)
    d=dict(mode=r['mode'],pinned=r['pinned'],trials=len(new['attempts']),pivot=pivots,
           third=thirds,bind_faults=faults(p),retained=len(final),directions=len(directions(first)),
           old_incomplete=[k for k,v in orig.items() if v['faults']],
           unchanged_clock_lower=common(p,q),omit=[p['omit'],q['omit']],cost=[cost(p),cost(q)],
           grips=[j for j,(a,b) in enumerate(zip(p['score'],q['score'])) if a!=b])
    if ctrl:d['controls']=ctrl
    if i in (77,120,124):
        d['third_ms']=[[orig[k]['third_ms'],row['third_ms'],row['probe_ms']] for k,row in final.items()]
    a,b=groups(p),groups(q)
    details=dict(old=orig,new=final,old_bind=bind(p),new_bind=bind(q),attempts=new['attempts'],
                 motions=sorted(directions(q)),rh_delta=[sum(len(v) for (j,_),v in b.items() if j==k)
                 -sum(len(v) for (j,_),v in a.items() if j==k) for k in range(len(p['score']))])
    return d,details


def write(path,rows):
    raw=(json.dumps(rows,sort_keys=True,allow_nan=False,indent=2)+'\n').encode()
    if path.exists():assert path.read_bytes()==raw
    else:path.write_bytes(raw)


def main():
    rows,full={},{}
    for i in c.IDS:
        rows[i],full[i]=compare(i)
        print(i,rows[i],flush=True)
    sums=[[sum(row['cost'][player][i] for row in rows.values()) for i in range(4)] for player in (0,1)]
    output=dict(parent=c.OLD,candidate=NEW,cost_fields=['RH','non_basic_RH','moving_groups_3plus','binds'],
                total=sums,rows=rows)
    write(c.OUT/f'{NEW}-detail.json',full)
    write(HERE/f'{NEW}-checks.json',output)
    print('Totals',sums)


if __name__=='__main__':main()
