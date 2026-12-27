"""Boundary controls, trace integrity and independent negative requests."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import json,os,sys

HERE=Path(__file__).resolve().parent
player=Path(sys.argv[1]).resolve()
os.chdir(player)
sys.path.insert(0,str(player))
import reader,voice15,play,keybed
from r028 import ground28

pilot=json.loads((HERE/'frozen.json').read_bytes())['pilot']
cfg=pilot[0]['cfg']
bindings=(voice15.Player.prepare,voice15.Player.finger,play.perform,keybed.Bed.commit)
out={}
assert all(getattr(reader,'round0'+str(k)) is reader.chains for k in range(23,29))

def get(**kw):
    p=reader.chains(**dict(cfg,**kw))
    assert sha256(reader.verified28(p)).hexdigest()==p['round024']['sha256']
    assert reader.performance(p)['midi']==p['round024']['sha256']
    return p

def control(tag,**kw):
    p=get(**kw)
    q=get(**kw,anticipate=False)
    assert reader.verified28(p)==reader.verified28(q)
    trace=p['round024']
    assert not {'ground28','recovered28'} & trace.keys()
    out[tag]=trace['sha256']

control('terminal',passes=1,finish=None)
control('plain_sixth',text=cfg['text'].replace(':763',':6'))
control('unfigured',text=cfg['text'].replace(':85n3',''))
control('incomplete_preparation',text=cfg['text'].replace(':763',':76'))
control('passing',study=dict(landings={j:'pass' for j in [3,7,11]}))
control('written_out',passes=1,finish=None,text=' | '.join([cfg['text']]*3+[cfg['finish']]))
control('within',text=cfg['text']+' | C3*2 G2*2',finish=None)
control('reference',study=dict(mode='reference'))
for suffix,kw in [('explicit',dict(passes=2)),('implied',dict(passes=1,text='|: '+cfg['text']+' :|'))]:
    r=get(**kw)
    trace=r['round024']
    assert [x['clause'] for x in trace['details']['approaches']]==['return','before-finish']
    out[suffix]=trace['sha256']
assert out['implied']==out['explicit']
q=get(study=dict(landings={7:'pass'}))
assert [r['event'] for r in q['round024']['details']['approaches']]==[3,11]
out['skip_one']=q['round024']['sha256']
raw=get()
trace=raw['round024']
assert trace['ground28']['selected']
assert [r['clause'] for r in trace['details']['approaches']]==['return','return','before-finish']
trace['ground28']['selected']=False
try:
    reader.verified28(raw)
except ValueError:
    pass
else:
    raise AssertionError('Tampered evidence accepted')
try:
    get(study=dict(landings={3:'v'}))
except ValueError as exc:
    assert 'requested v' in str(exc)
else:
    raise AssertionError('Misread the written third')
options=[r['cfg'] for r in pilot[0:10]]
def run(kw):
    return get(**kw)['round024']['sha256']
with ThreadPoolExecutor(max_workers=3) as pool:
    digests=list(pool.map(run,options))
assert digests==[r['reserved']['midi'] for r in json.loads((HERE/'results.json').read_bytes())['pilot']['details'][:10]]
assert bindings==(voice15.Player.prepare,voice15.Player.finger,play.perform,keybed.Bed.commit)
(HERE/'guards.json').write_text(json.dumps(dict(player=player.name,controls=out,concurrent=digests,
    invalid=['tampered decision','wrong third']),indent=1)+'\n')
print(len(out),len(digests))
