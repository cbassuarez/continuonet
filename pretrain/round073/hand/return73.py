"""Compare the two views of history on the corrected figures, with the same earlier hands."""
from pathlib import Path
import sys,json
from contextlib import ExitStack
from unittest.mock import patch
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]/'round072/hand'))
import strand72 as test
import cues70,search70
OUT=D.parents[2]/'local/round073/hand'
def normalized(v,seed):
    context=ExitStack()
    context.enter_context(patch.object(test,'OUT',OUT))
    if seed==752001:
        context.enter_context(patch.object(test,'C','C3*2 D3:6 | F3*2 Eb3:6'))
    if v=='071':
        # Use the editor's explicit B natural in the pre-fix reference.
        for mod in (cues70,search70,test):
            context.enter_context(patch.object(mod,'B',mod.B.replace('G2:#','G2:n3')))
    return context
def path(v,seed,k):return OUT/f'chain-{v}-{seed}-{k}.json'
def compare(seed,k):
    a,b=[json.loads(path(v,seed,k).read_bytes())for v in ('071','073')]
    for v,row in zip(('071','073'),(a,b)):
        assert row['parent']==test.spec(v)['after_sha256']
    for key in ('source','middle','lastBlock'):assert a['configuration'][key]==b['configuration'][key]
    assert a['counts']['same']==len(a['records']) and a['span']==8 and b['span']==16
    for first,now in zip(a['records'],b['records'],strict=True):
        assert first[0]==now[0]
        if now[1]=='isolated':assert first[2]in now[2:]
    (D/f'chain-{seed}-{k}.json').write_text(json.dumps(dict(previous=a,new=b),indent=1)+'\n')
    print(b['counts'])
if __name__=='__main__':
    v=sys.argv[1]
    if v=='check':compare(*map(int,sys.argv[2:]))
    else:
        test.earlier.init(v)
        with normalized(v,int(sys.argv[2])):test.test(v,*map(int,sys.argv[2:]))
