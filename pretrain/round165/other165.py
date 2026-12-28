"""Locate the fifteen changed comparisons in earlier independent regression programs."""
from pathlib import Path
import sys
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D.parent/('round'+v))for v in ('163','143','106','095')]
from capture163 import capture,load
import cross95,sections106,retained143

def cases():
    for group in ('dev','fresh','draw','off'):
        for (name,c,x),(label,d,y) in zip(sections106.read('161',group),sections106.read('165',group),strict=True):
            assert (name,c)==(label,d)
            if x.get('midi')!=y.get('midi'):
                assert x['played']==y['played']=='wave'
                assert {k for k in x if x[k]!=y[k]}<={'attempts','blocks','issues','gaps','midi'}
                yield 'section-'+group+'-'+str(name),c,x,y
    a,b=[cross95.read(v)for v in ('161','165')]
    assert len(a)==576 and a.keys()==b.keys()
    for n,c in cross95.cases():
        x,y=a[n],b[n]
        if x==y:continue
        assert {k for k in x if x[k]!=y[k]}=={'hands','midi','segments'}
        for s,t in zip(x['segments'],y['segments'],strict=True):
            assert dict(s,contacts=t['contacts'])==t
        yield 'style-'+n,c,x,y
    for group in ('transfer','later','further','guard','unseen'):
        a,b=[retained143.read(v,group)for v in ('161','165')]
        assert a.keys()==b.keys()
        for n,c,w in retained143.jobs(group):
            x,y=a[n],b[n]
            if x==y:continue
            assert {k for k in x if x[k]!=y[k]}=={'keys','midi'}
            yield 'arrival-'+group+'-'+n,c,x,y

def inputs(tag):
    assert tag=='previous'
    return [(n,c)for n,c,x,y in cases()]

def records(v):
    readings=load(v,'previous',inputs)
    for n,c,x,y in cases():
        prior=x if v=='161'else y
        r=readings[n]
        assert r['mode']=='wave'and r['midi']==prior['midi'],n
        if n.startswith('arrival-') and v=='165':
            assert all(s['a']>=max(u for t,u,m,h in y['window'])for s in r['slots']if 'reply164'in s['flow'])
    return readings
if __name__=='__main__':
    capture(sys.argv[1],'previous',inputs)
    print(len(records(sys.argv[1])))
