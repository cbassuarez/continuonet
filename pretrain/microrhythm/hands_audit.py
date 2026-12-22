"""Read back the real player, including held contacts at the boundary and failed prompts."""
from collections import Counter
from pathlib import Path
import hashlib,json,sys

BASE=Path(__file__).resolve().parents[2]/'local/rhythm/micro-04'
D=BASE/'hands'
sys.path.insert(0,str(BASE/'player'))
import keyaudit,substitution15


def audit():
    result=json.loads((D/'results.json').read_text())
    totals,grips,lines=Counter(),Counter(),Counter()
    inherited=[]
    evidence={}
    for name,v in result.items():
        branch='sweep/' if name.startswith('sixths-extra') else 'short/' if name.startswith('short-extra') else ''
        ref=D/(name+'-reference.mid') if name.startswith('sevenths') else BASE/'live'/branch/'gestures'/(name+'.mid')
        original=keyaudit.decode(ref.read_bytes())
        midi=(D/(name+'.mid')).read_bytes()
        assert hashlib.sha256(midi).hexdigest()==v['digest']
        ns,tm,q=keyaudit.decode(midi)
        assert q==original[2]
        bass=lambda seq: [(a,m) for a,b,m,h in seq if h==0]
        assert bass(ns)==bass(original[0])
        p=json.loads((D/(name+'.json')).read_text())
        assert keyaudit.scan(ns,tm,q)['passed']
        assert substitution15.verify(ns,tm,q,p['fingering']['assignments'])
        clock=keyaudit.clock(tm)
        def ms(a,b):
            return round((clock(b)-clock(a))/(q*1000),3)
        if not v['passed']:
            assert not v['previous_passed']
            inherited.append(name)
        totals.update({k:v['checks'].get(k,0) for k in ['explicit','slots','weak','hard','missing','cadential_gaps']})
        totals.update(passed=int(v['passed']),cases=1,changed=int(v['changed']))
        lines.update(t['id'] or 'plain' for t in v['lines'])
        keyed={(m,a):b for a,b,m,h in ns if h==2}
        for touch in v['touches']:
            i=touch['slot']
            g=p['voicelines'][i]['grip04']
            uid=g['id']
            grips[uid]+=1
            old={m:(a,b) for a,b,m,h,*_ in g['original'] if h=='R'}
            new={m:(a,keyed[m,a]) for a,b,m,h,*_ in g['proposal'] if h=='R'}
            actual={}
            if uid.startswith('it-gas') or uid in ('fr-a-207','fr-a-208'):
                x,=new.keys()-old.keys()
                a,b=new[x]
                actual.update(pitch=x,duration_ms=ms(a,b))
                if uid.startswith('it-gas'):
                    assert all(t<=a<b<u for m,(t,u) in new.items() if m!=x)
                    assert all(any(k==m and t<a<b<u and h==2 for t,u,k,h in ns) for m in g['held'])
                else:
                    first=min(new,key=lambda m: abs(m-x) if m<x else 100)
                    last=min(new,key=lambda m: abs(m-x) if m>x else 100)
                    if uid.endswith('208'):first,last=last,first
                    assert new[first][0]<a<b<=new[last][0]<new[first][1]
            elif uid.startswith('fr-c-'):
                top=max(new)
                x,y=old[top]
                a,b=new[top]
                actual.update(pitch=top,delayed_ms=ms(x,a),lifted_ms=ms(b,y))
                if uid=='fr-c-sus':assert a>x
                elif b>=y:totals['early_lift_absorbed']+=1
            else:
                pitches=sorted(new,reverse=uid.endswith('306'))
                a,b,c=[new[m] for m in pitches]
                assert a[0]<b[0]<c[0]<min(a[1],b[1])
            evidence.setdefault(name,[]).append(dict(uid=uid,slot=i,**actual))
    assert len(result)==96 and len(inherited)==2
    sums=dict(totals=totals,previous_failures=inherited,grips=grips,lines=lines)
    print(sums)
    (D/'audit.json').write_text(json.dumps(dict(sums,evidence=evidence),indent=1)+'\n')


if __name__=='__main__':audit()
