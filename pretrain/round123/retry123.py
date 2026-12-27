"""Withdraw only the order of the hand's first retry on a sustained dominant."""
from pathlib import Path
from unittest.mock import patch
import sys,json

D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'round120'))
from panel120 import dominant,measure,run,save

def observe(c):
    import reader,keyaudit
    p=reader.chains(**c)
    proof=measure(p,c,(4,5))
    ns,_,_=keyaudit.decode(reader.verified24(p))
    hand={(a,m):b for a,b,m,h in ns if h==2}
    here,past=p['voicelines'][5],p['voicelines'][4]
    touches=past.get('speaking',{})
    releases={(b,m)for (a,m),b in hand.items()}
    for (t,m),(u,k)in zip(touches.get('contacts',()),touches.get('lifts',()),strict=True):
        assert (t,m)in hand and (u,k)in releases and k==m and u<t
    return dict(midi=proof['midi'],contacts=proof['contacts'],onsets=proof['total'],
        gap=proof['gap'],returns=len(touches.get('contacts',())),
        cadence=proof['cadence'],written=proof['written'],bass=proof['lower'],
        retries=p['fingering']['retries'],lifts=here.get('lifts15'),
        next=[[a,m,b]for (a,m),b in sorted(hand.items())if 19200<=a<20160])

def compare(v):
    spec=run.init(v)
    from r123 import change123
    c=dict(dominant,florid=1.)
    with patch.object(change123,'retries',lambda p,i,f:(i-1,i,i-2,i-3)):
        old=observe(c)
    new=observe(c)
    assert new==observe(c)
    assert old['retries'][0]==new['retries'][0]
    j,f=new['retries'][0]
    assert j==5 and min(x[0]for x in f['notes'])>=19200
    # The played clock can move the release by a tick. The obligation
    # here is an actual lift at the onset of the previously denied octave.
    start,= [a for a,b,m,h in f['notes']if m==64 and h==2]
    end,= [b for m,a,b,t in new['lifts']if m==64 and a==start and t==f['tick']]
    if v in ('123','125'):assert (start,end,f['tick'])==(19225,20057,19802)
    assert end>f['tick'] and [start,64,f['tick']]in new['next']
    assert any(a==f['tick'] and m==72 for a,m,_ in new['next'])
    assert new['returns']>old['returns']==0 and new['gap']<old['gap']
    for k in ('written','cadence'):assert old[k]==new[k]
    return dict(checkpoint=spec['checkpoint'],prior=old,current=new)
if __name__=='__main__':
    v=sys.argv[1]
    doc=compare(v)
    file=D.parent/('round'+v)/'retry.json'
    if '--check'in sys.argv:assert json.loads(file.read_bytes())==json.loads(json.dumps(doc))
    else:save(file,doc)
    print({tag:[d['onsets'],d['returns'],d['gap'],len(d['retries'])]for tag,d in list(doc.items())[1:]})
