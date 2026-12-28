"""Frozen comparison between groups, clocks and a within-run permutation."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from fit162 import *

def normalized(s):
    return re.sub(r'[^a-z]','',unicodedata.normalize('NFD',s.lower()))
def name(k):
    r=m.catalog[k]
    if 'composer'in r:return normalized(r['composer'])
    s=re.findall(r'\(([^()]*)\)\s*$',r['work'])
    return normalized(s[-1])if s else ''
def common():
    credited={name(k)for k in keys if book[k]['part']=='fit'}
    return {k for k in keys if not name(k)or name(k)in credited
            or any(x in name(k)for x in ('bach','buxtehude','couperin'))}

def solutions(b):
    lock=(D/'LOCK.md').read_text()
    for f in ('fit162.py','development.json'):assert digest(D/f)in lock
    assert json.loads((D/'development.json').read_bytes())==exams(b)
    main=pool(balance(b['main']));skips=pool(balance(b['skips']))
    w=fit(main,'turn',.05)
    q,info=byte(w)
    return dict(zero=w*0,bias=fit(skips,'mean',0),distance=fit(main,'travel',.05),curve=w,q8=q),info

def bounds(w):
    # Over all legal interval pairs for two skips, 180 ms between outer keys.
    x=np.array([geometry([0,i,i+j],1)for i in range(-9,10)for j in range(-9,10)
               if min(abs(i),abs(j))>=3 and max(abs(i),abs(j),abs(i+j))<=12])
    assert all(x[:,10]==1)
    def ms(k):return 180/(1+np.exp(x@w[k]))-90
    d=ms('curve')
    return dict(min=float(d.min()),max=float(d.max()),byteMaxMs=float(abs(d-ms('q8')).max()))
def interval(r):
    # Nonparametric interval across credited players, descriptive with very few groups.
    rng=np.random.default_rng(162)
    choose=rng.integers(0,len(r),(20000,len(r)))
    return np.quantile(r[choose].mean(1),[.025,.975],axis=0).tolist()
def one(tab,w):
    mat=pool(tab)
    scores={arm:loss(mat,v).tolist()for arm,v in w.items()}
    by={}
    for p,(m,c)in tab.items():
        by[p]=dict(counts=c,loss={arm:loss(m,v).tolist()for arm,v in w.items()})
    delta={}
    for arm in ('curve','q8'):
        for base in ('zero','bias','distance','shuffle'):
            rows=[]
            for k,r in by.items():
                a=r['loss']
                old=a[arm][1]if base=='shuffle'else a[base][0]
                rows.append(np.array(old)-a[arm][0])
            g=np.stack(rows)
            delta[arm+'-'+base]=dict(gain=g.mean(axis=0).tolist(),wins=int((g.mean(1)>0).sum()),
                   interval=interval(g),paired=interval(g.mean(1)))
    return dict(players=len(by),loss=scores,counts=sum((p['counts']for p in by.values()),Counter()),
          deltas=delta,linearMs=45*float((w['curve']@mat[0,:K,:K]@w['curve'])**.5),by=by)
def compare(b,w):
    r={}
    for tag in ('skips','insideSkips','certainSkips','return','across','main','inside','broad','small'):
        tab=balance(b[tag])
        r[tag]=one(tab,w)
    tab=balance(b['skips'])
    enough={p:y for p,y in tab.items()if y[1]['n']>=20}
    if enough:r['twenty']=one(enough,w)
    distinct=balance(b['skips'],common())
    if distinct:r['distinct']=one(distinct,w)
    main=r['skips']
    decisions={k:bool(min(v['gain'])>0 and (not k.endswith('-zero')or 2*v['wins']>main['players']))
             for k,v in main['deltas'].items() if not k.endswith('distance')}
    return dict(decisions=decisions,passed=all(decisions.values()),panels=r)
def short(part,result):
    print(part,result['passed'])
    for tag,s in result['panels'].items():
        x=s['deltas']
        a=x['curve-zero']
        print(tag,s['counts']['n'],str(a['wins'])+'/'+str(s['players']),
              np.round([1000*y for k in ('curve-zero','curve-bias','curve-shuffle','q8-zero')for y in x[k]['gain']],4),
              round(s['linearMs'],4))
    print(result['panels']['skips']['deltas']['curve-zero'])
def main():
    w,q=solutions(inputs('fit'))
    print(bounds(w))
    for part in ('magna','archive'):
        result=compare(inputs(part),w)
        short(part,result)
        save(part+'-checks',dict(bounds=bounds(w),**result))
if __name__=='__main__':main()
