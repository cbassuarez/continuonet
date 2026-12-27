"""Cadential motion under correction, measured at the sounding keyboard.

An interior attack is counted independently of a source tag. Inspect both
because a rearticulation can occur on a held pitch, and a very close group
with multiple finger contacts can still be a single displacement.
"""
from pathlib import Path
import sys,json
from collections import Counter
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'round080'))
from assess80 import read,pan,path

def window(p,a,b,ms,tags):
    contacts=[(r['tick'],r['pitch']) for r in p['hands'] if r['track']==2 and a<=r['tick']<b]
    # Same tempo within a written slot. A late strike by a distinct finger
    # need not be an ornament, so do not use this as the only measure.
    assert len(contacts)==sum(tags.values())
    interior=[m for t,m in contacts if (t-a)*ms/(b-a)>=min(.20*ms,155)]
    marked=sum(v for k,v in tags.items()if k not in ('resolution','place','spread'))
    return dict(contacts=len(contacts),movingAttacks=marked,moving=bool(marked),
                later=len(interior),delayedPair=len(interior)>=2,
                returning=len(set(m for t,m in contacts))<len(contacts))
def compare(a,b,arm):
    totals=Counter();events=[]
    for src,out in zip(read(a,arm),read(b,arm),strict=True):
        p=src['result'];q=out['result']
        assert dict(src,result=q)==out
        if 'refusal'in p:continue
        assert 'refusal'not in q
        if p['midi']!=q['midi']:totals['different']+=1
        for left,right in zip(p['targets'],q['targets'],strict=True):
            totals['sites']+=1
            assert all(left[k]==right[k]for k in ('prior','root','degree','onset','join','end','duration','ring'))
            if left['hits'] and not right['hits']:totals['removed']+=1
            if not left['hits'] and right['hits']:totals['introduced']+=1
            ix=left['i'];changed={}
            for region,start,stop,time in [('before','onset','join','duration'),('after','join','end','ring')]:
                old,new=(window(r,t[start],t[stop],t[time],t[region])for r,t in ((p,left),(q,right)))
                for k in old:
                    for name,v in (('old',old),('new',new)):
                        totals[f'{region}.{k}.{name}']+=v[k]
                    if old[k]!=new[k]:
                        how='lost' if old[k]>new[k]else 'gained'
                        totals[f'{region}.{k}.{how}']+=1
                if old!=new:changed[region]=[old,new]
            if changed:
                events.append(dict(seed=src['seed'],degree=src['degree'],slot=ix,change=changed))
    return dict(first=pan.sha(path(a,arm).read_bytes()),second=pan.sha(path(b,arm).read_bytes()),
                total=totals,events=events)

def summary(a,b):
    data={name:compare(a,b,name)for name in ('stop','internal','repeat')}
    total=Counter()
    for s in data.values():total.update(s['total'])
    return dict(before=a,after=b,total=total,panels=data)
if __name__=='__main__':
    a,b=sys.argv[1:]
    z=summary(a,b)
    for k in ('moving','movingAttacks','later','delayedPair','returning'):
        print(k,*(tuple(z['total'][f'{w}.{k}.{v}']for v in ('old','new','lost','gained'))for w in ('before','after')))
    print(z['total']['removed'],z['total']['introduced'])
    (D.parent/('round'+b)/('heard-'+a+'.json')).write_text(json.dumps(z,indent=1)+'\n')
