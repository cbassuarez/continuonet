"""Audit realized notes, pitch order, hand, timing, ending choice and coverage separately."""
from pathlib import Path
from collections import Counter
import sys,json
D=Path(__file__).resolve().parent
PRE=D.parent
sys.path[:0]=[str(D),str(PRE/'round089'),str(PRE/'round092')]
from cross95 import read,path,sha
from changes89 import read as regression
from compare92 import elapsed,kind,material,pitch,line,terminal
def clock(a,b):
    h,k=a['hands'],b['hands']
    seen={}
    for label,cond in [('bass',lambda r:r['track']==0),('left',lambda r:r['hand']=='L'),
                        ('right',lambda r:r['hand']=='R')]:
        rows=[r for r in h if cond(r)];other=[r for r in k if cond(r)]
        identity=lambda z:[(r['pitch'],r['track'],r['hand'])for r in z]
        if identity(rows)!=identity(other):
            seen[label+'Identity']=1
            continue
        t,u=elapsed(a['tempo']),elapsed(b['tempo'])
        seen[label+'OnMs']=max([abs(round(t(0,r['tick'])-u(0,s['tick']),4))for r,s in zip(rows,other)]+[0.])
        seen[label+'OffMs']=max([abs(round(t(0,r['end'])-u(0,s['end']),4))for r,s in zip(rows,other)]+[0.])
        seen[label+'Finger']=sum(r['finger']!=s['finger']for r,s in zip(rows,other))
        seen[label+'Timing']=sum((r['tick'],r['end'])!=(s['tick'],s['end'])for r,s in zip(rows,other))
    return seen

def panel(v,name):
    def get(z):
        if name=='cross':return sha(path(z)),read(z)
        if name=='regression':
            s,t,x=regression(z)
            return s,{str(i)+'/'+r['case']:p for i,(r,p)in enumerate(zip(t,x,strict=True))}
        f,a=material(z,name)
        return sha(f),a
    old,a=get('089');new,b=get(v)
    assert a.keys()==b.keys()
    obs=Counter();diff=[];maxima=Counter()
    for label,p in a.items():
        q=b[label];obs['jobs']+=1
        if 'refused'in p or 'refused'in q:
            obs['refusedThen']+='refused'in p
            obs['refusedNow']+='refused'in q
            obs['recovered']+='refused'not in q
            obs['lost']+='refused'not in p
            continue
        obs['notes']+=len(q['hands'])
        if name!='regression':
            obs['short']+=sum('small'in s for s in q['segments'])
            obs['adjusted']+=sum('room92'in s for s in q['segments'])
            obs['direct']+=sum(bool(s['directed'])for s in q['sites'])
            obs['sites']+=len(q['sites'])
        if p['midi']==q['midi']:
            assert p['hands']==q['hands']
            obs['identical']+=1
            continue
        obs['changed']+=1
        flags=clock(p,q)
        obs['over25']+=flags.get('bassOnMs',0)>25
        flags['pitchOrder']=pitch(p)!=pitch(q)
        if name=='regression':
            for k in ('b','bass','bind','flight','grip','holds','marks','pinned','start','support','written'):
                flags[k]=p[k]!=q[k]
            def choice(row):return {k:v for k,v in (row['end']or{}).items()if k!='original'}
            flags['end']=choice(p)!=choice(q)
            flags['prototype']=p['end']!=q['end']
            flags['act']= [(r['m'],r['hand'],r['kind'],r['i'])for r in p['acts']]!=[
                              (r['m'],r['hand'],r['kind'],r['i'])for r in q['acts']]
        else:
            flags['written']=p['score']!=q['score']or p['marks']!=q['marks']
            flags['fixed']=line(p)!=line(q)
            flags['end']=terminal(p)!=terminal(q)
            flags['choice']=list(map(kind,p['segments']))!=list(map(kind,q['segments']))
            flags['site']=len(p['sites'])!=len(q['sites'])
            for x,y in zip(p['sites'],q['sites']):
                flags['site']|=any(x[k]!=y[k]for k in ('i','prior','root','degree','forced'))
                flags['stepLost']=flags.get('stepLost',False)or bool(x['directed'])and not y['directed']
                flags['thirdLost']=flags.get('thirdLost',False)or bool(x['early'])and not y['early']
            flags['unexplained']=not any('room92'in s for s in q['segments'])
        for k,z in flags.items():
            if k.endswith('Ms'):maxima[k]=max(maxima[k],z)
            else:obs[k]+=int(z)
        diff.append(dict(id=label,**{k:z for k,z in flags.items()if z}))
    return dict(old=old,new=new,counts=obs,maxMs=maxima,diff=diff)

def audit(v):
    panels=['listening','early','later','dense','regression']
    if v=='095':panels.append('cross')
    return dict(source=sha(Path(__file__)),reader=v,panels={name:panel(v,name)for name in panels})
if __name__=='__main__':
    for v in sys.argv[1:]:
        doc=audit(v)
        for name,result in doc['panels'].items():
            print(v,name,{k:x for k,x in result['counts'].items()if x},result['maxMs'].get('bassOnMs'))
        (PRE/('round'+v)/'audit95.json').write_text(json.dumps(doc,indent=1)+'\n')
