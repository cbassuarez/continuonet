"""Exercise the generated Python bridge exactly as an ordinary worker would."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import json,os,sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OUT=ROOT/'local/round030/edits'
OUT.mkdir(parents=True,exist_ok=True)
SITE=Path(os.environ.get('CONTINUONET_SITE',ROOT.parent/'cbassuarez.github.io'))
P=Path(sys.argv[1]).resolve()
assert __debug__
manifest=P/'r030/manifest.json'
meta=json.loads((manifest if manifest.is_file() else P/'r029/manifest.json').read_bytes())
assert all(sha256((P/k).read_bytes()).hexdigest()==v for k,v in meta['files'].items())
assert meta['sha256']==sha256(json.dumps(meta['files'],sort_keys=True).encode()).hexdigest()
os.chdir(P)
sys.path[:0]=[str(P),str(ROOT/'dev')]
import sequence,reader,keyaudit,substitution15,acoustics11
source=(SITE/'public/labs/continuonet/bridge.py').read_bytes()
bridge=sequence.bridge(source)
scope={}
exec(compile(bridge,'bridge.py','exec'),scope)
PINS=dict(player=meta['sha256'],site=sha256(source).hexdigest(),adapter=sha256(Path(sequence.__file__).read_bytes()).hexdigest(),
          bridge=sha256(bridge).hexdigest())
PANEL=json.loads((ROOT/'pretrain/round029/frozen.json').read_bytes())['cases']
OLD=json.loads((ROOT/'pretrain/round028/stream/frozen.json').read_bytes())['items']
MS=960000
Q=960


REPLIES=[]
def request(cfg):
    native=reader.chains
    captured=[]
    def observe(**kwargs):
        p=native(**kwargs)
        captured.append(p)
        return p
    with patch.object(reader,'chains',observe):
        raw=scope["realize"](json.dumps(cfg))
        REPLIES.append(sha256(raw.encode()).hexdigest())
        result=json.loads(raw)
    if 'error'in result:
        assert not captured
        return result,None
    p,=captured
    blob=reader.verified29(p)
    assert sha256(blob).hexdigest()==result['sha256'] and result['seed']==cfg['seed']
    assert result.get('join29')==json.loads(json.dumps(p['round024'].get('join29')))
    return result,p
