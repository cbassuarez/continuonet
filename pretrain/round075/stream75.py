"""Replay actual winning browser jobs and compare the complete audio clock with the joined keys."""
from pathlib import Path
from hashlib import sha256
import sys,json,os
from unittest.mock import patch
D=Path(__file__).resolve().parent;ROOT=D.parents[1]
HERE=Path(sys.argv[1]).resolve()if len(sys.argv)>1 else D
L=ROOT/'local'/HERE.name
sys.path[:0]=[str(ROOT/'dev'),str(D.parent)]
from round054.regression import capture
import sequence
def load(f):return json.loads(f.read_bytes())
def digest(b):return sha256(b).hexdigest()
def main():
    run=load(HERE/'stream.json')
    f=L/run['local']
    assert digest(f.read_bytes())==run['digest']
    obs=load(f)
    spec=load(HERE/'candidate.json')
    info=load(HERE/'routes.json')['info']
    assert run['session']==info['session']and run['checkpoint']==spec['checkpoint']
    code=(Path(os.environ.get('CONTINUONET_SITE',ROOT.parent/'cbassuarez.github.io'))/'public/labs/continuonet/bridge.py').read_bytes()
    assert digest(code)==info['bridge']
    module=sequence.bridge(code)
    assert digest(module)==info['transportBridge']
    ver=HERE.name[-3:]
    capture.check(L/spec['source'],ver,spec['after_sha256'])
    import reader,keyaudit
    from r071 import motif70
    from r024.ledger24 import fingerprint
    sys.path.insert(0,str(D.parent/'round029'))
    from timeline29 import append,test
    script={}
    exec(compile(module,'bridge.py','exec'),script)
    root=reader.chains
    assert script['reader'] is reader and root is getattr(reader,'round'+ver)
    seen=[]
    def observe(*a,**kw):
        piece=root(*a,**kw)
        seen.append(piece)
        return piece
    turns=[];closing=None;hist=None
    for i,stage in enumerate(run['parts']):
        job,=[a for a in obs['answers']if a['result'].get('join29',{}).get('after',{}).get('digest')==stage['after']]
        cfg,=[v['config']for v in obs['requests']if(v['worker'],v['id'])==(job['worker'],job['id'])]
        assert cfg['continuation']['after']==hist
        c=dict(cfg,tries=1,seed=stage['seed'])
        with patch.object(reader,'chains',observe):
            replay=json.loads(script['realize'](json.dumps(c)))
        assert replay==job['result'] and len(seen)==i+1
        assert digest(reader.verified24(seen[-1]))==replay['sha256']
        join=replay['join29']
        assert join['before']==(hist and hist['digest'])
        hist=join['after'];body=hist['body']
        assert fingerprint(body)==hist['digest']==stage['after']
        closing=append(closing,body['physical'],join['pause_ms'])
        assert test(closing)
        span=len(motif70.prefix(hist)[0]) if not stage['last'] else 0
        assert span==(0 if stage['last']else min(16,8*(i+1)))
        offers=[v['return70']['events']for v in seen[-1]['voicelines']if v.get('return70')]
        choice=seen[-1]['round024'].get('response71')
        turns.append(dict(seed=c['seed'],first=cfg['seed'],midi=stage['midi'],memory=span,
                          offers=offers,decision=choice and choice['status'],pause=join['pause_ms']))
    clock=keyaudit.clock(closing['tempo'])
    def at(t):return clock(t)/960000000
    # Equal keys can be voiced in either assignment order. Compare within pitch.
    expected=sorted((r['pitch'],at(r['tick']),at(r['end']))for r in closing['rows'])
    heard=sorted((m,x,y)for m,x,y,u in obs['depressed'])
    assert [r[0]for r in heard]==[r[0]for r in expected]
    delta=max(abs(x-y)for a,b in zip(heard,expected,strict=True)for x,y in zip(a[1:],b[1:],strict=True))
    print(len(heard),round(delta*1000,5),turns[-1],flush=True)
    assert delta<.003 and len(heard)==run['attacks']
    receipt=dict(archive=spec['after_sha256'],stream=run['digest'],turns=turns,contacts=len(expected),
                 hand=fingerprint(closing),maxErrorSeconds=delta)
    (HERE/'joined.json').write_text(json.dumps(receipt,indent=1)+'\n')
if __name__=='__main__':main()
