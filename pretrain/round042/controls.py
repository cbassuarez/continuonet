"""Score each prospective control on an identical snapshot and redo every changed draw."""
from pathlib import Path
from copy import deepcopy
from unittest.mock import patch
import sys,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from runner import init,L,cases

def test(root):
    reader=init(root)
    from r042 import memory42 as mem
    import keyaudit,substitution15
    common=mem.select
    def sample(read,args,kw,prior,keep):
        # Same performed prefix and original Gumbels for every control.
        # Only the first unaltered solve may be reused, never a replay.
        cache=[]
        def selected(*a,**k):
            if mem._active.get()[2] is not None:
                return read(*a,**k)
            if not cache:
                cache.append(read(*a,**k))
            return deepcopy(cache[0])
        def run():
            p=common(selected,args,kw,prior,keep)
            raw=keyaudit.decode(reader.verified42(p))
            assert keyaudit.scan(*raw)['passed'] and substitution15.verify(*raw,p['fingering']['assignments'])
            trace=p['round024']
            return dict(sha=trace['sha256'],report=trace.get('memory42'))
        row['full']=run()
        for mode in ('recent','prior-muted','timing','cue-muted'):
            def correction(xs,lag):return mem.net.score(xs,lag,mode)
            with patch.object(mem,'correction',correction):
                row[mode]=run()
        return cache[0]
    path=L/'controls.jsonl'
    with path.open('w') as out,patch.object(mem,'select',sample):
        for i,cfg in cases():
            row=dict(line=i,seed=cfg['seed'])
            p=reader.chains(**cfg)
            row['reference']=p['round024']['sha256']
            assert reader.verified42(p)
            print(json.dumps(row),file=out,flush=True)
if __name__=='__main__':test(sys.argv[1])
