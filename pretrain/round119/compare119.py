"""Distinguish proposals from sounded responses, with names changed at otherwise fixed inputs."""
from collections import Counter
from pathlib import Path
from hashlib import sha256
import sys,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from panel119 import L,save,inspect,examples
def read(v,arm):
    fn=L/(v+'-'+arm+'.json')
    packet=json.loads(fn.read_bytes())
    assert packet['checkpoint']==json.loads((D.parent/('round'+v)/'candidate.json').read_bytes())['checkpoint']
    return packet['cases']
def study(v='119'):
    zero=read('117','native');data=read(v,'native')
    exact=read(v,'uniform')if v=='119'else {}
    assert set(data)==set(zero)==set(dict(examples()))
    out=dict(checkpoint=json.loads((D.parent/('round'+v)/'candidate.json').read_bytes())['checkpoint'])
    out['counts']=by={}
    for k,z in data.items():
        base=zero[k]
        name=k.split('-')[1]
        counts=by.setdefault(name,Counter())
        counts['requests']+=1
        if 'failed'in z or 'failed'in base:counts['fail']+=1;continue
        assert z['figures']==base['figures']
        for field in ('cadence','lower','clock','midi'):counts[field]+=int(z[field]!=base[field])
        if name=='chaconne':
            other=data[k.split('-')[0]+'-passacaille']
            counts['versusPassacaille']+=z['midi']!=other.get('midi')
        if k in exact:counts['versusUniform']+=z['midi']!=exact[k]['midi']
        for i,family,gain,hits in z['marks']:
            counts[family]+=1
            counts['additional']+=len(hits)
            counts['gained']+=gain>0
        for i,m,ring,held,attack in z['touch']:
            counts['carryVote'if ring else'separateVote']+=1
            counts['carried']+=ring*held
            counts['reattacked']+=(1-ring)*attack
        counts['lineVotes']+=len(z['lines'])
    out['digests']={k:sha256(json.dumps(r,sort_keys=True).encode()).hexdigest()for k,r in data.items()}
    return out
def main(v):
    data=study(v)
    print(data['counts'])
    t=D.parent/('round'+v)
    save(t/'responses.json',data)
    save(t/'styles.json',inspect(v))
    if v=='119':save(D/'base.json',inspect('117'))
if __name__=='__main__':main(sys.argv[1])
