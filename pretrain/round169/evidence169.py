"""Measure issued timing by both hand and meter, retaining the original grouping tolerance."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from collections import Counter,defaultdict
from statistics import median
from panel169 import read,write,comparison,plans,L,D,fp
import json

def edges(r):
    z=[]
    for k,(t,us)in enumerate(r['clock']):
        prev=z[-1]if z else (0,0.,0)
        z.append((t,prev[1]+(t-prev[0])*prev[2],us/960000))
    def time(t):
        a,u,d=next(q for q in z[::-1]if q[0]<=t)
        return u+(t-a)*d
    return time
def groups(notes,time,x,end,spread=60.):
    out=[]
    for t,u,m,h in notes:
        if h!=2 or not x<=t<end:continue
        if not out or time(t)-time(out[-1][0])>spread:out.append((t,[]))
        out[-1][1].append(m)
    return out
def measure(notes,time,x,w=960):
    keys=groups(notes,time,x,x+w)
    if not keys:return [0,0]
    t,ms=keys[0]
    spread=time(t)-time(x)
    contact=3 if len(set(ms))>1 else 2 if any(h==2 and a<t<u for a,u,m,h in notes)else 1
    if spread>60:y=2
    elif len(keys)==1:y=1
    elif len(keys)>2:y=5
    else:y=3+int(3*(time(keys[1][0])-time(x))>=2*(time(x+w)-time(x)))
    return [contact,y]
def cells(r,x,count):
    return [measure(r['notes'],edges(r),x+k*960)for k in range(count)]
def equal(q,y):return [sum(a[k]==b[k]for a,b in zip(q,y,strict=True))for k in range(2)]
def effect(a,b):
    changes=[d for i,t,v,d in b['entries']if d]
    if not changes:return []
    out=[]
    for d in changes:
        x,n=d['start'],len(d['before'])
        old=cells(a,x,n);new=cells(b,x,n);actual=cells(a,x-2880,n)
        assert old==d['before']and new==d['now']
        q,r=equal(actual,old),equal(actual,new)
        positions=lambda name:[round((t-x)/960,3)for m,x0,lift,t,end in d[name]]
        counts=lambda row:len(groups(row['notes'],edges(row),x,x+960*n))
        out.append(dict(t=x,prior=actual,used=d['previous'],before=old,after=new,fromQ=positions('original'),
            toQ=positions('edits'),agreement=[b-a for a,b in zip(q,r,strict=True)],groups=counts(b)-counts(a),
            effectiveBpm=round(60000/(edges(a)(x+960)-edges(a)(x)),3)))
    return out
def summary(label,mode):
    rows=read(label+'-'+mode);base=read(label+'-control')
    assert rows['plans']==base['plans']==fp(list(plans(label)))
    by={};edits={};fail=[]
    for name,x in rows['rows'].items():
        a=base['rows'][name]
        z=by.setdefault(name.split('-')[-1],Counter())
        z['requests']+=1
        if 'error'in a or 'error'in x:
            fail.append((name,a.get('error'),x.get('error')));continue
        diff=comparison(a,x)
        for k in ('hands','issued','bass','structure','clock','flow','exit','total','exact'):
            assert diff[k],(name,k)
        z['verified']+=1;z['contactCount']+=x['n'];z['figureHits']+=x['total']
        z['responses']+=len(x['entries']);z['waves']+=len(x['flow'])
        z['netNotes']+=x['n']-a['n']
        if diff['same']:continue
        z['changed']+=1
        assert x['n']>=a['n']
        part=effect(a,x)
        assert part,name
        if mode=='proof':assert all(d['prior']==d['used']for d in part)
        edits[name]=part
        for d in part:
            z['netGroups']+=d['groups']
            z['contactMatches']+=d['agreement'][0];z['rhythmMatches']+=d['agreement'][1]
            z['moved']+=len(d['fromQ'])==len(d['toQ'])
            z['increased']+=len(d['fromQ'])<len(d['toQ'])
    s=sum((q['changed']for q in by.values()))
    print(label,mode,'changed',s,'grounds',len({k.split('-')[0]for k in edits}),'extra',sum(q['netNotes']for q in by.values()),
        'pulse agreement',*(sum(z[k]for z in by.values())for k in ('contactMatches','rhythmMatches')))
    return dict(stats=by,edits=edits,fail=fail,inputs=rows['plans'],study=rows['code'],checkpoint=rows['seed'])
if __name__=='__main__':
    out={}
    for label in sys.argv[1:]:
        out[label]={}
        for mode in ('proof','proof-rotate','proof-withdraw'):
            if (L/(label+'-'+mode+'.json.gz')).exists():out[label][mode]=summary(label,mode)
    (D/'native.json').write_text(json.dumps(out,indent=1)+'\n')
