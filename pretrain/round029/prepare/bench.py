"""Replay one frozen planner per job on R028, retaining each raw native result locally."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import json,os,sys,time,gzip,pickle
for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):
    os.environ[k]='1'
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
PRIOR=ROOT/'pretrain/round028'
OLD=ROOT/'local/round028'
OUT=ROOT/'local/round029/prepare'
PLAYER=OLD/'player-63e9d31926b2'
pin=json.loads((HERE/'frozen.json').read_bytes())
for name,digest in pin.items():
    assert sha256((HERE/name).read_bytes()).hexdigest()==digest
manifest,=PLAYER.glob('r0*/manifest.json')
files=json.loads(manifest.read_bytes())['files']
assert all(sha256((PLAYER/k).read_bytes()).hexdigest()==v for k,v in files.items())
os.chdir(PLAYER)
sys.path[:0]=[str(PLAYER),str(HERE),str(PRIOR)]
import reader,keyaudit,substitution15,prepare29 as m
from r028 import ground28 as g
from r028.hand import hand28 as h

def panels():
    yield 'fresh',json.loads((HERE/'cases.json').read_bytes()),[None]*192
    frozen=json.loads((PRIOR/'frozen.json').read_bytes())
    for k in ['pilot','test']:
        yield k,frozen[k],json.loads((OLD/(k+'-reserved.json')).read_bytes())['rows']
    winner=json.loads((PRIOR/'whole.json').read_bytes())['matched']['major']['winners'][0]
    cfg={k:v for k,v in winner['config'].items() if k not in ('silent','tries')}
    yield 'whole',[dict(cfg=cfg,degree='V',design='Cm')],[dict(midi=winner['sha256'])]


def attempt(cfg):
    try:p=reader.chains(**cfg)
    except reader.NoReading as exc:
        return dict(declined=[r.get('stage') for r in exc.args[1]])
    trace=p['round024']
    midi=reader.verified28(p)
    d=keyaudit.decode(midi)
    assert keyaudit.scan(*d)['passed'] and substitution15.verify(*d,p['fingering']['assignments'])
    assert sha256(midi).hexdigest()==trace['sha256']
    assert p['seed']==cfg['seed'] and p['key']==cfg['key']
    assert not p['counterpoint']['unprepared'] and not p['counterpoint']['parallels']
    return dict(midi=trace['sha256'],p=p)


def pair(cfg,prev):
    calls=[]
    offers=[]
    native=h.plan
    def planner(base,packet,respond):
        calls.append(1)
        if (cfg.get('study') is not None or cfg.get('match_clock') or
                cfg.get('lead','original')!='original' or cfg.get('ninth34','score')!='score'):
            return m._NATIVE(base,packet,respond)
        return m.plan(base,packet,respond,report=offers)
    def hand(p,*a,**kw):
        return p if 'prepare29' in p['round022'] else native(p,*a,**kw)
    with patch.object(g,'plan',planner),patch.object(h,'plan',hand):
        new=attempt(cfg)
    assert len(calls)<=1 and g.plan is m._NATIVE and g.prove is m._PROVE
    # The one native planner result passes through unchanged absent selection.
    # Repeat failed jobs and every prospective search separately under R028.
    old=attempt(cfg) if offers or 'declined' in new else new
    if prev is not None:
        assert old.get('midi')==prev.get('midi') and old.get('declined')==prev.get('declined')
    return dict(new=new,old=old,calls=len(calls),offers=offers)


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    initial=time.monotonic()
    for label,items,expected in panels():
        for i,(item,prev) in enumerate(zip(items,expected,strict=True)):
            out=OUT/(label+'-'+str(i)+'.pkl.gz')
            if '--resume' in sys.argv and out.is_file():continue
            try:
                result=pair(item['cfg'],prev)
                record=dict(label=label,i=i,item=item,result=result,pin=pin)
                out.write_bytes(gzip.compress(pickle.dumps(record,protocol=5),compresslevel=1))
            except Exception:
                print(label,i,item,flush=True)
                raise
            if result['offers'] or i%12==0 or 'declined' in result['new']:
                print(label,i,round(time.monotonic()-initial,1),
                      [o.get('reason','selected') for o in result['offers']],
                      result['new'].get('declined',''),flush=True)
    print('seconds',round(time.monotonic()-initial,2),flush=True)

if __name__=='__main__':main()
