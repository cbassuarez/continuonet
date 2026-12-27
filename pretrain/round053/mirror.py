"""Replay the actual fresh Play requests and use the chosen native hand after each cut."""
from pathlib import Path
from hashlib import sha256
import os,json,sys
D=Path(__file__).resolve().parent
ROOT=D.parents[1]
sys.path.insert(0,str(ROOT/'dev'))
import sequence

def main(player):
    live=json.loads((D/'live.json').read_bytes())
    info=json.loads((D/'routes.json').read_bytes())['info']
    assert not live['errors'] and live['session']==info['session']
    lab=Path(os.getenv('CONTINUONET_SITE',ROOT.parent/'cbassuarez.github.io'))/'public/labs/continuonet'
    src=sequence.bridge((lab/'bridge.py').read_bytes())
    assert sha256(src).hexdigest()==info['transportBridge']
    os.chdir(player)
    sys.path.insert(0,str(player))
    bridge={}
    exec(compile(src,'bridge.py','exec'),bridge)
    assert bridge['reader'].chains is bridge['reader'].round053
    evidence={}
    for name,record in live['cases'].items():
        stages=evidence[name]=[]
        after=None
        for heard in record['heard']:
            sent,=[x for x in record['sent'] if x['seed']<=heard['seed']<x['seed']+4 and
                 x.get('before')==heard.get('before') and x.get('keep')==heard.get('keep')]
            cfg=sent['config']
            if 'continuation' in cfg:
                assert sent.get('before')==(after['digest'] if after else None)
                cfg['continuation']['after']=after
            call=json.loads(bridge['realize'](json.dumps(cfg)))
            assert call['seed']==heard['seed'] and call['sha256']==heard['midi'],name
            assert len(call['notes'])==heard['notes']
            j=call.get('join29')
            if j:
                after=j['after']
                assert after['digest']==heard['after'] and after['body']['closed']==heard['closed']
            stages.append(dict(seed=call['seed'],midi=call['sha256'],hand=heard.get('after')))
        print(name,len(stages),flush=True)
    (D/'mirror.json').write_text(json.dumps(evidence,indent=1)+'\n')
if __name__=='__main__':main(Path(sys.argv[1]).resolve())
