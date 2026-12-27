"""Native, serialized baseline. Fresh target observations sealed separately from development."""
from pathlib import Path
import sys,json,pickle,gzip,traceback
from contextlib import nullcontext
D=Path(__file__).resolve().parent
PRE=D.parents[1]
ROOT=PRE.parent
OUT=ROOT/'local/round061/arrival'
BASE=ROOT/'local/round060/player-8c05a98e33df'
SEAL='9529e292080c6fb400d2e447b433058e29c4b81fe1988117ddea5d2a956782f9'
FROZEN='ff4cd1ee22dd4b2f9fc47fc38bb8b7563fa5ce8e34196827340c2722ea305dad'
sys.path.insert(0,str(PRE/'round033/recognize'))
import run as fixed
sha=fixed.digest
def get(file):return json.loads(file.read_bytes())
def configs(stage):
    info=get(D/'frozen.json')
    assert sha((D/'frozen.json').read_bytes())==FROZEN
    for name,f in [('panel','panel.json'),('plan','PLAN.md'),('method','freeze61.py')]:
        assert sha((D/f).read_bytes())==info[name]
    if stage=='dev':
        old=get(PRE/'round054/trials/panel.json')
        for i in [14,20,21]:
            yield 'trials'+str(i),old[i]['jobs']['single'],0
        for i in [24,26,27,28,30]:
            case=get(PRE/'round059/transfer/panel.json')[i]
            yield 'line'+str(i),dict(case['whole'],style=case['styles'][0]),2*case['width']+1
    elif stage=='prior':
        prior=PRE/'round045/transfer/panel.json'
        assert sha(prior.read_bytes())=='237ef914a242e03dd0e10af63d65736d3aa4b5096baaa2a4aced9facde591902'
        for i,case in enumerate(get(prior)):yield str(i),case['cfg'],0
    else:
        assert stage=='held'
        for i,case in enumerate(get(D/'panel.json')):yield str(i),case['cfg'],0
def init(player=BASE,seal=SEAL):
    assert __debug__ and sys.dont_write_bytecode and fixed.pins(player,True)['archive']==seal
    fixed.init(player)
def snapshot(stage,player=BASE,seal=SEAL):
    init(player,seal)
    import reader,mr09,keyaudit,substitution15
    bank=[]
    for key,cfg,clock in configs(stage):
        before=fixed.encode(cfg)
        try:
            with (fixed.fixed(clock) if clock else nullcontext()):p=reader.chains(**cfg)
            raw=reader.verified24(p)
            dec=keyaudit.decode(raw)
            assert keyaudit.scan(*dec)['passed'] and substitution15.verify(*dec,p['fingering']['assignments'])
            assert mr09.verify(p,dec)==p['mr09']['joined'] and reader.performance(p)['midi']==sha(raw)
            bank.append((key,p,None))
        except reader.NoReading as exc:bank.append((key,None,str(exc)[:450]))
        assert before==fixed.encode(cfg)
        print(key,flush=True)
    dest=OUT/(player.name+'-'+stage+'.gz')
    value=(seal,FROZEN,bank)
    if dest.exists():
        old=pickle.loads(gzip.decompress(dest.read_bytes()))
        assert fixed.encode(old)==fixed.encode(value)
    else:dest.write_bytes(gzip.compress(pickle.dumps(value,5),mtime=0))
def load(stage,player=BASE,seal=SEAL):
    stored,frozen,bank=pickle.loads(gzip.decompress((OUT/(player.name+'-'+stage+'.gz')).read_bytes()))
    assert seal==stored and frozen==FROZEN
    assert [a for a,b,c in configs(stage)]==[a for a,b,c in bank]
    return bank
if __name__=='__main__':
    snapshot(sys.argv[1],*((Path(sys.argv[2]).resolve(),sys.argv[3]) if len(sys.argv)>2 else ()))
