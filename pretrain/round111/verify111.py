"""All labels except the archive id and its signature are required to match on timed cases."""
import sys,json
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D),str(D.parent/'round095')]
from baseline111 import pan,L,scores
from capture110 import load
from verify95 import rebuild
def read(path):return json.loads(path.read_bytes())
def get(v,label):return read(D.parent/('round'+v)/(label+'.json'))
def test():
    rebuild('111')
    ids=('110','111')
    out={};target={}
    for v in ids:
        sig=get(v,'candidate')['after_sha256']
        s=out[v]=dict(archive=sig)
        for run in ('ab','ba'):
            rec=read(L/f'{v}-{run}.json')
            assert rec['requests']==pan.fp(dict(scores())) and rec['archive']==sig
            wall=cpu=verify=0.;times={}
            for k,r in rec['samples'].items():
                wall+=r.pop('read')
                verify+=r.pop('verify')
                times[k]=r.pop('cpu')
                cpu+=times[k]
                assert r==target.setdefault(k,r)
            s[run]=dict(cpu=cpu,perCase=times,wall=wall,verify=verify)
        for k in ('regression','accepted'):assert get(v,k)['archive']==sig
    assert get('111','contacts')['archive']==out['111']['archive']
    for phase in ('ab','ba'):assert out['111'][phase]['cpu']<out['110'][phase]['cpu']
    assert get('111','regression')['jobs']==get('110','regression')['jobs']
    for what in ('ledgers','responses','contacts','native','bridge','invalid'):
        assert get('111','accepted')[what]==get('110','accepted')[what]
    exact={}
    for tag in ('common','fresh'):
        a,b=[load(v,tag,'byte')for v in ids]
        for x in (a,b):
            for z in x.values():del z['us']
        assert a==b
        exact[tag]=dict(n=len(a),sha256=pan.fp(a))
    doc=dict(readers=out,checks=target,matched=exact,
            reduction=1-sum(out['111'][z]['cpu']for z in ('ab','ba'))/sum(out['110'][z]['cpu']for z in ('ab','ba')))
    (D/'receipt.json').write_text(json.dumps(doc,indent=1)+'\n')
    print(doc['matched'],doc['reduction'])
if __name__=='__main__':test()
