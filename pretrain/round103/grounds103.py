"""Development only. Read the ordinary written inputs in the site's ground collection."""
from pathlib import Path
from collections import Counter
import sys,re,gzip,json
from hashlib import sha256
D=Path(__file__).resolve().parent
PRE=D.parent
L=PRE.parent/'local'/D.name
sys.path.insert(0,str(PRE/'round092'))
from capture92 import run,pan
def presets():
    site=(PRE.parent.parent/'cbassuarez.github.io/public/labs/continuonet/presets.js').read_text()
    group=site.split("'Grounds and stock basses': [")[1].split('],')[0]
    for line in group.splitlines():
        if 'name:' not in line:continue
        kv=dict(re.findall(r"(\w+): '([^']*)'",line))
        yield kv['name'],dict(text=kv['b'],meter=kv['m'],key=kv['k'],style=kv['g'],
            **(dict(finish=kv['f']) if 'f'in kv else {}))
def continued(c,after=None):
    notes=[n for n in c['text'].split() if n!='|']
    return dict(c,finish=' '.join(notes[:2]),continuation=dict(keep=len(notes)*c['passes'],after=after))
def cases(start=0,end=8):
    for i,(name,s)in enumerate(presets()):
        for j in range(start,end):
            for mode in ('plain','open'):
                seed=1030000+1000*i+j
                f=dict(s,passes=1,instrument='harpsichord',timing='auto',florid=1,closing='key',
                    school=('continuo','diruta','couperin','santamaria')[j%4],seed=seed,bpm=(68,82,108,94)[(i+j+(j//4))%4])
                yield (name,j,mode),(f if mode=='plain' else continued(f))
def record():
    samples=list(cases())
    if len(samples)!=128:raise ValueError('Ground inventory changed')
    packet=dict(cases=pan.fp(samples),trials=[])
    spec=run.init('095');packet['source']=spec['after_sha256']
    import reader
    count=Counter()
    for k,c in samples:
        try:p=reader.chains(**c)
        except ValueError as exc:
            count['failed']+=1;packet['trials'].append([k,dict(failed=str(exc)[:195])]);continue
        raw=reader.verified24(p)
        assert sha256(raw).hexdigest()==reader.performance(p)['midi']
        count['read']+=1
        count.update(a['kind'] for a in p['actions'] if a['hand']=='L' and not a['bass'])
        packet['trials'].append([k,p])
        if len(packet['trials'])%16==0:print(k,count,flush=True)
    run.write(L/'ordinary.json.gz',packet)
def observations():
    packet=json.loads(gzip.decompress((L/'ordinary.json.gz').read_bytes()))
    assert packet['source']==json.loads((PRE/'round095/candidate.json').read_text())['after_sha256']
    samples=list(cases());assert packet['cases']==pan.fp(samples)
    for (k,c),(idx,p)in zip(samples,packet['trials'],strict=True):
        assert k==tuple(idx)
        yield k,c,p
if __name__=='__main__':record()
