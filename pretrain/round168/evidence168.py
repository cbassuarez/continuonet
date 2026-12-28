"""Aggregate the geometry, physical proofs, staff, controls and requested seeds. No model import."""
from pathlib import Path
from hashlib import sha256
import sys,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from play168 import L
from corpus168 import rows,identity
from study168 import report,compare

def read(stem):return json.loads((L/(stem+'.json')).read_bytes())
def fp(path):return sha256(path.read_bytes()).hexdigest()
def parents():
    return {v:json.loads((D.parent/f'round{v}'/'candidate.json').read_bytes())['after_sha256']for v in ('165','167')}

def pairs(panel):
    n=read(panel+'-base');t=read(panel+'-staged')
    same={}
    for mode,raw in [('base',n),('staged',t)]:
        v=read(panel+'-167-'+mode)
        for key in ('midi','hands','seed'):
            assert all(d[key]==e[key]for d,e in zip(raw,v,strict=True))
        same[mode]=sum(d==e for d,e in zip(raw,v,strict=True))
    assert all(d['seed']==p['seed']==cfg['seed']for d,p,(_,cfg,i)in zip(n,t,rows(panel),strict=True))
    a=report(n);b=report(t)
    assert a['ok']==b['ok']==len(n)and not any(a['checks'])and not any(b['checks'])
    delta=compare(n,t)
    assert not delta['collateral']and not delta['newProof']and not delta['newExtra']
    assert sum(d!=p for d,p in zip(n,t) if not d['extra'])==0
    if panel=='controls':assert n==t
    else:assert b['extra']==b['half']==0
    return dict(input=identity(panel),native=a,staged=b,matched_parent_rows=same,
                matched_parent_midi_hands_seeds=len(n),change=delta,
                rightKeyedFifthMs=[sum(d['five']for d in seq)for seq in (n,t)],
                literalRoleChanges=sum(d['role']!=y['role']for d,y in zip(n,t)))

def controls():
    a=read('holds-167-base');b=read('holds-167-staged')
    assert a==b
    ok=[d for d in a if 'midi'in d]
    return dict(cases=len(a),accepted=len(ok),sameRefused=[d['requested']for d in a if 'midi'not in d],
                verifiedContacts=sum(d['count']for d in ok),rank84=sum(d['rank']=='8+4'for d in ok),
                doubled=sum(d['registered']for d in ok),held=sum(len(d['holds'])for d in ok),
                sevenths=sum(d['writtenSeventh']for d in ok),
                leadingSix=sum(d['leadingSix']for d in ok),writtenSix=sum(d['role']=='6'for d in ok))

def joined(v):
    a=read('joined-'+v+'-base');b=read('joined-'+v+'-staged')
    x,y=a['calls'],b['calls']
    assert len(x)==len(y)==8
    for z,w in zip(x,y):
        assert z['seed']==z['requested']==w['seed']==w['requested']
        for key in ('roles','left','left_fingers','exit_left','cut','pause','released','retained'):
            assert z[key]==w[key]
    changed=[i+1 for i,(z,w)in enumerate(zip(x,y))if z['midi']!=w['midi']]
    assert changed==[4]and x[3]['full'] and y[3]['sixOnly']==0
    slots={k:[z[3][k]for z in (x,y)]for k in ('midi','grip','length','five','six','sixOnly','issued','exit')}
    return dict(contacts=[a['count'],b['count']],requestedAccepted=[d['seed']for d in x],
                pauses=[d['pause']for d in x],changed=changed,allLeftFingersAndBassExact=True,
                fourth=slots,witnesses=[a['witness'],b['witness']])

def diag():
    z=read('screened')
    assert len(z)==432
    for d in z:assert d['seed']==d['before']['seed']==d['after']['seed']==d['after']['requested']
    stats={}
    for mode in ('before','after'):
        vals=[d[mode]for d in z]
        stats[mode]=dict(badGrip=sum(any(m%12==2 for m in d['grip'])for d in vals),
            sustained=sum(d['half']for d in vals),full=sum(d['full']for d in vals),
            anySixNoFifth=sum(d['alone']for d in vals),noFifth=sum(not d['five']for d in vals))
    changed=sum(d['before']['midi']!=d['after']['midi']for d in z)
    assert changed==stats['before']['badGrip']and stats['after']['badGrip']==0
    a=read('diagnosis-base');b=read('diagnosis-staged')
    for seq in (a,b):
        for events in seq.values():
            assert all(d['seed']==d['requested']for d in events)
    assert a['actual']==b['actual']and all(d['exact']for d in a['actual'])
    assert all(x['midi']==y['midi'] for x,y in zip(a['examples'],b['examples'])if x['figure'])
    q=read('notation')
    return dict(guideDraws=3000,proposedSixths=len(z),changed=changed,screened=stats,
      sameSeeds=True,staffPitchClasses=q['fourth'],staffWorkerCalls=q['keys'],maxClockError=q['clockError'],
      exactNativeReplies=len(a['actual']),runs={k:[len(a[k]),sum(x['midi']!=y['midi']for x,y in zip(a[k],b[k]))]
            for k in ('actual','first','fixed','studio','examples')})

def main():
    data=dict(parents=parents(),files={f:fp(D/f)for f in ['plain168.py','stage168.py','corpus168.py']},
      methods={k:pairs(k)for k in ('dev','controls','fresh')},joins={v:joined(v)for v in ('165','167')},
      controls=controls(),protocol=read('guard-167'),diagnosis=diag())
    (D/'evidence.json').write_text(json.dumps(data,indent=1,sort_keys=True)+'\n')
    print('verified',data['controls'],data['diagnosis'])
if __name__=='__main__':main()
