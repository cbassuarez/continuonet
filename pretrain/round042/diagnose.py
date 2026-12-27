"""Characterize disagreements without relaxing the reader."""
from pathlib import Path
import sys,json,os
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import probe,runner
reader=runner.init(sys.argv[1])
import keyaudit
from r042 import memory42 as m
from r024.ledger24 import canonical
native=m.compare
def compare(p,raw,q,seen,site):
    j=site['event']
    r=keyaudit.decode(reader.verified42(q))
    cut=round(p['bass'][j][1]*960)
    def delta(a,b,*args):
        return sorted(set(a)-set(b))
    def keys(f):return [n for n in f[0] if n[0]<cut or n[3]!=2]
    a,b=m.witness(p,raw,j)[0],m.witness(q,r,j)[0]
    print('lost',delta(keys(raw),keys(r))[:5], 'gained',delta(keys(r),keys(raw))[:5],'protected',a['protected'], 'cut',cut)
    print('changed',[k for k in a if a[k]!=b[k]],'protected keys lost',delta(a['keys'],b['keys'])[:7])
    print('earlier fingers',set(canonical(n) for n in p['fingering']['assignments'] if n['tick']<cut)==set(canonical(n) for n in q['fingering']['assignments'] if n['tick']<cut))
    return native(p,raw,q,seen,site)
m.compare=compare
for k,v in probe.requests().items():
    if k.endswith('-stroke') or '-arc-' in k:
        print(k)
        probe.play(v)
for i,cfg in runner.cases():
    if cfg['seed'] in [420007,420008,420036,420041]:print(cfg['seed']);reader.chains(**cfg)
