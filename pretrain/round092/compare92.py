"""Compare verified contacts of every paired reading, preserving unknowns."""
from pathlib import Path
from collections import Counter
import json,sys
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D),str(D.parent/'round090')]
from capture92 import load,path,sha
from dense92 import read,file
from evidence90 import elapsed

def material(v,block):
    if block=='dense':return file(v),read(v)
    return path(v,block),load(v,block)
def pitch(p):
    return [(x['pitch'],x['track'])for x in p['hands']]
def lower(p):
    return [(x['tick'],x['pitch'])for x in p['hands']if not x['track']]
def line(p):
    return [(s['i'],r[0],r[1],r[2])for s in p['segments']for r in s['contacts'] if r[3]=='resolution']
def terminal(p):return (p['ending']or{}).get('mode')
def kind(s):
    return tuple(s.get(k)for k in ('action','kind','family','route','rank','grip'))
def differences(a,b):
    timed=[]
    if pitch(a)==pitch(b):
        prev,now=elapsed(a['tempo']),elapsed(b['tempo'])
        for p,q in zip(a['hands'],b['hands'],strict=True):
            delta=now(0,q['tick'])-prev(0,p['tick'])
            if delta!=0:timed.append([p['pitch'],p['tick'],p['track'],round(delta,4)])
    return timed
def compare(v,w,block):
    prior,x=material(v,block)
    current,y=material(w,block)
    assert x.keys()==y.keys()
    totals=Counter();changes=[];tight=[];blocked=[]
    for label,p in x.items():
        q=y[label]
        totals['jobs']+=1
        totals['beforeRefusal']+='refused'in p;totals['afterRefusal']+='refused'in q
        if 'refused'in p or 'refused'in q:
            totals['lost']+='refused'in q and 'refused'not in p
            totals['recovered']+='refused'in p and 'refused'not in q
            blocked.append(dict(label=label,prior=p.get('refused'),current=q.get('refused'),newDigest=q.get('midi')))
            continue
        assert p['score']==q['score']and lower(p)==lower(q)
        for a,b in zip(p['sites'],q['sites'],strict=True):
            totals['sites']+=1
            assert all(a[k]==b[k]for k in ('i','prior','root','degree','forced'))
            totals['lostStep']+=bool(a['directed']and not b['directed'])
            totals['lostThird']+=a['early']and not b['early']
            totals['addedOctave']+=bool(b['hits']and not a['hits'])
            totals['lostBass']+=a['attacked']and not b['attacked']
            totals['conflict']+=bool(b['wrong']and not a['wrong'])
        touch=[]
        for s,t in zip(p['segments'],q['segments'],strict=True):
            assert s['i']==t['i']
            if s.get('small'):
                a=s['small'];b=t.get('small')
                totals['earlierShort']+=1
                totals['earlierSpread']+=a['interleaved']
                totals['earlierClose']+=a['interleaved']and a['clear']<60
                if s.get('room92')!=t.get('room92'):
                    touch.append(dict(slot=s['i'],before=a,after=b))
                    if t.get('room92'):
                        u=t['room92']
                        assert b and b['interleaved'] and u['now'][0]<u['support']<u['now'][1]
                        projected=elapsed(q['tempo'])(u['support'],u['now'][1])
                        stale=abs(projected-b['clear'])>=.001
                        totals['staleSupport']+=stale
                        if stale:touch[-1]['plannedMs']=projected
                        assert b['clear']>a['clear']
                        totals['expanded']+=1
                        totals['changedWhenAlreadyClear']+=a['clear']>=73
                if not b:totals['lostShort']+=1
            if t.get('small'):
                b=t['small']
                totals['newShort']+=1
                assert b['reset']>=48
                if b['interleaved']and b['clear']<60:
                    totals['newClose']+=1;tight.append([label,t['i'],b['clear']])
            if 'room92'in t:totals['annotations']+=1
        if p['midi']==q['midi']:
            totals['unchanged']+=1
            assert p['hands']==q['hands']
            continue
        totals['changed']+=1
        flags=dict(order=pitch(p)!=pitch(q),count=p['n']!=q['n'],
            slotChoice=list(map(kind,p['segments']))!=list(map(kind,q['segments'])),
            ending=terminal(p)!=terminal(q),written=p['marks']!=q['marks'],
            resolution=line(p)!=line(q),lower=[r for r in p['hands']if r['track']!=2]!=[r for r in q['hands']if r['track']!=2],
            tempo=p['tempo']!=q['tempo'],unexplained=not touch)
        totals.update(flags)
        changed=sorted(k for k,v in flags.items()if v)
        shifts=differences(p,q)
        changes.append(dict(label=label,old=p['midi'],new=q['midi'],touch=touch,changed=changed,
            maxBassShiftMs=max([abs(d)for _,_,h,d in shifts if not h]+[0.]),
            moved=shifts if block=='listening'else len(shifts)))
    return dict(original=sha(prior),latest=sha(current),counts=totals,changes=changes,remaining=tight,problems=blocked)

def audit(v):
    jobs={}
    for panel in (('listening','early','dense')if v=='092'else('listening','early','later','dense')):
        jobs[panel]=compare('089',v,panel)
    if v=='094':jobs['settled']=compare('093','094','dense')
    return dict(version=v,method=sha(Path(__file__)),jobs=jobs)
if __name__=='__main__':
    for v in sys.argv[1:]:
        z=audit(v)
        (D.parent/('round'+v)/'spacing92.json').write_text(json.dumps(z,indent=1)+'\n')
        for k,row in z['jobs'].items():
            print(v,k,{n:m for n,m in row['counts'].items()if m and n not in ('sites','tempo','unchanged')})
