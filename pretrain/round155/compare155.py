"""Compare original and answering sweeps, including the actually delivered remainders."""
import sys,json
from pathlib import Path
from collections import Counter
from statistics import median
D=Path(__file__).resolve().parent
P=D.parent
sys.path[:0]=[str(D),str(P/'round153')]
from audit153 import read,digest
from measure153 import summary
GESTURES=('circle','fan','arc','wave')
def motions(ws):
    counts=Counter()
    distances=[]
    for w in ws:
        x=w['line']
        n=len(x)
        steps=[y-z for z,y in zip(x,x[1:])]
        distances.extend(abs(d)for d in steps)
        counts.update(grips=1,strokes=n,spans=sum(len(w['moves']['answers'])for _ in [0])if w['moves']else 0,
          stepped=sum(abs(d)<=5 for d in steps),octaves=sum(abs(d)>=12 for d in steps),
          same=sum(d==0 for d in steps),turned=sum(d*e<0 for d,e in zip(steps,steps[1:])),
          aba=sum(d+e==0 for d,e in zip(steps,steps[1:])),
          abab=sum(len(set(x[j:j+4]))==2 for j in range(n-3)),
          ababa=sum(len(set(x[j:j+5]))==2 for j in range(n-4)),
          abcabc=sum(len(set(x[j:j+3]))==3 and x[j:j+3]==x[j+3:j+6] for j in range(n-5)),
          broad=sum(d*e>0 and e*f>0 for d,e,f in zip(steps,steps[1:],steps[2:])),
          literal16=sum(any(y[:-d]==y[d:]for d in range(2,9))
                         for y in (x[j:j+16] for j in range(n-15))))
    if distances:counts['meanStep']=round(sum(distances)/len(distances),4)
    return dict(counts)

def pairs(before,after,strict=True):
    assert before.keys()==after.keys()
    counts=Counter()
    changed=Counter()
    totals=Counter()
    errors={}
    byMode={}
    for k,a in before.items():
        b=after[k]
        totals['readings']+=1
        if 'failed'in a or 'failed'in b:
            if a!=b:errors[k]='availability'
            totals['failed']+=1
            continue
        totals['notes']+=a['total']
        bad=[m for m in ('lower','clock','positions','written','outside','mode','shape','ending','seam','requested','total')
             if a[m]!=b[m]]
        if bad or len(a['windows'])!=len(b['windows']):
            errors[k]=bad or 'lost windows'
            continue
        kind=a['mode'] or 'none'
        counts[kind]+=1
        diff=a['midi']!=b['midi']
        if diff:changed[kind]+=1
        if b['attempts']>a['attempts']:totals['addedRetries']+=1
        if not a['windows']:
            if diff:errors[k]='outside'
            continue
        active=False
        for u,v in zip(a['windows'],b['windows'],strict=True):
            conflict=[m for m in ('i','event','mode','grip','lo','hi','ms','lead','actual','time','entry','exit','blocks',
                                    'groups','gap','spread','pch','slots')if u[m]!=v[m]]
            if conflict:
                errors[k]=conflict
                continue
            totals['grips']+=1
            if u['keys']!=v['keys']:
                active=True
                totals['gripsChanged']+=1
                if not (v['moves'] and u['line']!=v['line'] and u['mode']!='wave' and u['lead']>=25
                        and u['line'][:6]==v['line'][:6] and u['line'][-6:]==v['line'][-6:]
                        and set(u['line'])==set(v['line'])):
                    errors[k]='unsupported new contacts'
            elif v['moves']:errors[k]='missing new contacts'
        if active!=diff:errors[k]='wrong contact delta'
    for g in GESTURES:
        w=lambda d:[v for row in d.values()for v in row.get('windows',[])if v['mode']==g]
        if counts[g]:
            byMode[g]=dict(both=counts[g],changed=changed[g],before=motions(w(before)),after=motions(w(after)))
    if strict:assert not errors,dict(list(errors.items())[:6])
    return dict(counts=totals,byMode=byMode,errors=errors,allBefore=summary(before),allAfter=summary(after))

def compare(v,reference='152',strict=True):
    return {group:pairs(read(reference,group),read(v,group),strict)for group in ('first','level')}

def report(z):
    print(z['counts'],'conflicts',len(z['errors']))
    for tag,sub in z['byMode'].items():
        print(tag,sub['changed'],'of',sub['both'],'| before / after')
        for scope,label in [('allBefore','before'),('allAfter','after')]:
            w=z[scope]['byMode'][tag];m=sub[label]
            print([w[k]['all']['over3']for k in ['lead','together']],
                w['together']['all']['longest'],w['changed'],*[m[k] for k in ('abcabc','abab','ababa','literal16','meanStep')])
if __name__=='__main__':
    v=sys.argv[1]
    doc=compare(v,strict='--inspect'not in sys.argv)
    for z in doc.values():report(z)
    if '--write'in sys.argv:
        (P/('round'+v)/'paired155.json').write_text(json.dumps(doc,sort_keys=True,indent=1)+'\n')
