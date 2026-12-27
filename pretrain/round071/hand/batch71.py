"""Preserve the one complete solution together with its remembered pulse, including refusals."""
from pathlib import Path
import sys,json,gzip
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]/'round070/hand'))
import panel70 as prior
from panel70 import *
from proof70 import evidence,pulse,movement
from cues70 import plan
from search70 import receiver,TRIALS,play,segment
OUT=PRE.parent/'local/round071/hand'
def capture(cfg):
    import reader
    outer=reader.chains
    performances=[]
    def save(*a,**kw):
        result=outer(*a,**kw)
        performances.append(result)
        return result
    with patch.object(reader,'chains',save):
        r=prior.capture(cfg)
    if r.get('error'):return r
    p=performances[-1];tr=p['round024']
    assert tr['sha256']==r['raw']
    r['response']=tr.get('response71')
    r['choice']=[v.get('entry14')for v in p['voicelines']]
    return r
def provenance(v,inputs,mode=None):
    return dict(sha=spec(v)['after_sha256'],series=pan.fp(inputs),mode=mode,
        script=pan.sha(Path(__file__).read_bytes()),base=prior.stamp(v,'hand',inputs))
def out(v,key,mode=None):
    return OUT/(spec(v)['source']+'-'+key+('-'+mode if mode else '')+'.json.gz')
def batch(v,key,inputs=jobs,mode=None):
    panel=list(inputs(key));assert panel
    rows=[];totals=Counter()
    for tag,cfg in panel:
        r=capture(cfg)
        rows.append(r);totals['calls']+=1;totals['reads']+=bool(hits(r))
        totals['refused']+=int('error'in r)
        if r.get('response'):
            res=r['response']
            totals[res.get('reason',res['status'])[:30]]+=1
        if len(rows)%8==0 or len(rows)==len(panel):print(key,tag,dict(totals),flush=True)
    earlier.write(out(v,key,mode),dict(stamp=provenance(v,panel,mode),rows=rows))
def read(v,key,inputs=jobs,mode=None):
    if v=='069' and inputs is jobs:return prior.get(v,key)
    data=json.loads(gzip.decompress(out(v,key,mode).read_bytes()))
    assert data['stamp']==provenance(v,list(inputs(key)),mode)
    return data['rows']
if __name__=='__main__':
    v=sys.argv[1]
    earlier.init(v)
    for key in sys.argv[2:]:batch(v,key)
