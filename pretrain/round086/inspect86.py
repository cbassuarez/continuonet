"""Compare timing changes to the actual returned key, independent of policy labels."""
from pathlib import Path
from collections import Counter
import json,sys
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D.parent/'round080'),str(D.parent/'round082')]
from assess80 import read,path,pan,summary
from heard82 import window
def returns(p):
    bass=[r['tick']for r in p['hands']if r['track']==0]
    upper=sorted((r['tick'],r['end'],r['pitch'])for r in p['hands']if r['track']==2)
    found=set()
    for k,(a,u,m)in enumerate(upper):
        if not any(a<t<u for t in bass):continue
        following=next(((x,y)for x,y,n in upper[k+1:]if n==m),None)
        if following is None:continue
        x,y=following
        if any(u<=t<x for t in bass):continue
        if any(u<=l<x and abs(n-m)<=7 and n!=m for l,r,n in upper):
            found.add((a,m,u,x))
    return found

def checks(v,arm):
    prior,now=read('085',arm),read(v,arm)
    result=Counter();examples=[]
    for old,new in zip(prior,now,strict=True):
        a,b=old['result'],new['result']
        assert dict(old,result=b)==new
        result['jobs']+=1
        if 'refusal'in a or 'refusal'in b:
            result['declined']+=1
            examples.append(dict(seed=old['seed'],degree=old['degree'],reason=b.get('refusal')))
            continue
        assert len(a['targets'])==len(b['targets'])
        if arm=='controls':
            assert not b['repair']and a['score']==b['score']and a['motions']==b['motions']
            if new['name']=='octave':
                assert b['targets'] and all(t['forced']and t['hits']for t in b['targets'])
        touches=[]
        for t,s in zip(a['targets'],b['targets'],strict=True):
            result['sites']+=1
            if bool(t['hits'])and not bool(s['hits']):result['removed']+=1
            if not t['hits']and s['hits']:result['introduced']+=1
            if s['hits']:result['doubled']+=1
            if t['early']and not s['early']:result['lostSnapshot']+=1
            if t['directed']and not s['directed']:result['lostStep']+=1
            if not t['directed']and s['directed']:result['addedStep']+=1
            if summary(t)['joint']and not summary(s)['joint']:result['lostJoint']+=1
            for q,p,prefix in [(t,a,'old'),(s,b,'new')]:
                result[prefix+'Step']+=bool(q['directed'])
                for k in ('attacked','wrong','early'):result[prefix+k.title()]+=int(q[k])
                for area,l,r,time in [('before','onset','join','duration'),('after','join','end','ring')]:
                    z=window(p,q[l],q[r],q[time],q[area])
                    for name,qty in z.items():result[prefix+'.'+area+'.'+name]+=qty
            if (bool(t['hits']),t['early'],bool(t['directed']))!=(bool(s['hits']),s['early'],bool(s['directed'])):
                touches.append([t['i'],t['hits'],s['hits'],t['directed'],s['directed']])
        if a['midi']==b['midi']:
            result['same']+=1
            result['refingered']+=a['hands']!=b['hands']
            continue
        earlier,current=returns(a),returns(b)
        changes=sorted(current-earlier)
        result['changed']+=1
        result['withNewReturn']+=bool(changes)
        result['differentTempo']+=a['clock']!=b['clock']
        result['shape']+=a['score']!=b['score']
        result['motionIntent']+=a['motions']!=b['motions']
        examples.append(dict(seed=new['seed'],name=new['name'],degree=new['degree'],introduced=changes,
                             old=sorted(earlier-current),touches=touches))
    return dict(prior=pan.sha(path('085',arm).read_bytes()),now=pan.sha(path(v,arm).read_bytes()),
                result=result,examples=examples)

def audit(v):
    data={a:checks(v,a)for a in ('controls','312','stop','internal','repeat')}
    total=Counter()
    for arm in ('stop','internal','repeat'):total.update(data[arm]['result'])
    return dict(round=v,panels=data,sixKeys=total)
if __name__=='__main__':
    for v in sys.argv[1:]:
        data=audit(v)
        for k,p in data['panels'].items():
            r=p['result']
            print(v,k,{z:r[z]for z in ['changed','withNewReturn','removed','introduced','doubled','lostStep','lostJoint','declined']})
        (D.parent/('round'+v)/'inspect86.json').write_text(json.dumps(data,indent=1)+'\n')
