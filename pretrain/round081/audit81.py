"""What had the player really changed before the passage started?"""
from pathlib import Path
from collections import Counter
import sys,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'round080'))
from assess80 import ARMS,read,compare,pan,path

def pin(p,cut,short=False):
    def project(r):
        if short and r['track']==2:return dict(r,end=min(cut,r['end']))
        return r
    rows={(r['tick'],r['pitch'],r['track']):project(r)
          for r in p['hands'] if r['tick']<cut or r['track']!=2}
    assert len(rows)==sum(r['tick']<cut or r['track']!=2 for r in p['hands'])
    return rows

def assess(ver,arm):
    stats=Counter()
    for old,now in zip(read('079',arm),read(ver,arm),strict=True):
        a,b=old['result'],now['result']
        assert dict(old,result=b)==now
        assert 'refusal'not in b
        if 'refusal'in a:
            stats['recovered']+=1
            continue
        assert all(a[k]==b[k]for k in ('score','hemi','clock','motions'))
        log=b.get('repair')or{}
        if a['midi']==b['midi']:
            assert a['hands']==b['hands']
            stats['unchanged']+=1
            if 'plan'not in log and any(t.get('released')for t in log.get('targets',())):
                stats['declinedWithAnnotations']+=1
            continue
        stats['changed']+=1
        assert log.get('plan') and arm!='controls'
        sites=log['targets']
        start=min(t['start']for t in sites)
        assert pin(a,start,True)==pin(b,start,True)
        stats['prefixAndLeftEqual']+=1
        annotated=Counter(tuple(row)for t in sites for row in t.get('released',()))
        stats['repeatedAnnotations']+=sum(annotated.values())-len(annotated)
        actual=pin(b,start)
        changed=0
        for k,r in pin(a,start).items():
            n=actual[k]
            if r==n:continue
            assert k[2]==2 and dict(r,end=n['end'])==n
            assert r['tick']<n['end']==start<r['end']
            assert any(t['start']==start and t['low']%12==r['pitch']%12 for t in sites)
            assert r.get('transfer',{}).get('end',-1)<start
            assert (k[0],k[1],r['end'],n['end'])in annotated
            changed+=1
        stats['firstBoundaryLifts']+=changed
        stats['alreadyIdentical']+=int(not changed)
        lookup=lambda t:{(r['tick'],r['pitch']):r['end'] for r in t['hands'] if r['track']==2}
        earlier,current=lookup(a),lookup(b)
        for t in sites:
            for onset,midi,old_end,end in t.get('released',()):
                assert onset<end==t['start']<old_end and midi%12==t['low']%12
                assert earlier[onset,midi]==old_end
                stats['unselectedLifts']+=int(current.get((onset,midi))!=end)
    rows=compare(ver,arm)
    assert not any(rows['outcomes'].get(k)for k in ('changedClean','intrusions','lostThird','lostStep','lostJoint'))
    return dict(file=rows['candidate'],stats=stats)
def report(v):
    byarm={arm:assess(v,arm)for arm in ARMS}
    total=sum((r['stats']for r in byarm.values()),Counter())
    if int(v)>=82:
        assert not any(total[k]for k in ('repeatedAnnotations','declinedWithAnnotations','unselectedLifts'))
    return dict(reference='079',version=v,panels=byarm,total=total)
if __name__=='__main__':
    v=sys.argv[1]
    data=report(v)
    print(data['total'])
    (D.parent/('round'+v)/'audit81.json').write_text(json.dumps(data,indent=1)+'\n')
