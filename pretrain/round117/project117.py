"""What actually leaves the projection when a source excludes the treble?"""
from pathlib import Path
from unittest.mock import patch
import sys,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from pedals117 import report,run,verify,continued,adapter,save

def check(v):
    spec=run.init(v)
    import reader
    from r029.join29 import state_of
    from r024.ledger24 import fingerprint
    from r117 import renew117 as renew
    api,sha=adapter()
    out=dict(checkpoint=spec['checkpoint'],bridge=sha,rows=[])
    for k in ('heard','bare','rest'):
        mask={}if k=='heard'else dict(hands=[[3,0,1,'bare']])if k=='bare'else dict(silent=[3])
        for body in (report,continued(report)):
            jobs=[]
            root=reader.chains
            def watch(*a,**kw):
                p=root(*a,**kw)
                jobs.append(p)
                return p
            with patch.object(reader,'chains',watch):
                reply=json.loads(api(json.dumps(dict(body,**mask))))
            assert not reply.get('error'),reply.get('error')
            p,=jobs
            proof=verify(p,body)
            assert proof['midi']==reply['sha256']
            assert p['voicelines'][3]['renew117']
            a,b=reply['bass'][3:5]
            hits=[m for m,t,u,h in reply['notes'] if t<b-.0001 and u>a+.0001]
            if k=='heard':assert max(hits)>50
            else:assert hits==([50] if k=='bare'else[])
            hand=None
            if 'continuation'in body:
                after=reply['join29']['after']
                work=state_of(after)
                rows=work['physical']['rows']
                sounded=[r['pitch']for r in rows if r['tick']<15360 and r['end']>11520]
                assert sorted(sounded)==sorted(hits)
                hand=fingerprint(work['physical'])
            out['rows'].append(dict(request=k,midi=proof['midi'],pitches=sorted(hits),hand=hand))
            print(k,hits,hand is not None,flush=True)
    # Denied fingering must put back the exact old keys, times and metadata.
    with patch.object(renew,'depleted',return_value=None):
        ref=reader.chains(**report)
    trial=renew.grips04.feasible
    count=0
    def refuse(p,i,events):
        nonlocal count
        if 1<=i<=4 and any(m in (65,69,74)and a>p.a for a,b,m,h,k,o in events if h=='R'):
            count+=1;return False
        return trial(p,i,events)
    with patch.object(renew.grips04,'feasible',refuse):
        again=reader.chains(**report)
    assert count>=4 and verify(ref,report)==verify(again,report)
    assert ref['actions']==again['actions'] and ref['voicelines']==again['voicelines']
    out['withdrawn']=count
    save(D.parent/('round'+v)/'project.json',out)
if __name__=='__main__':check(sys.argv[1])
