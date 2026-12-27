"""The control is local to a reader call and the winning history is immutable."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path
import json,sys,os
HERE=Path(__file__).resolve().parent
player=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(player))
os.chdir(player)
import reader
from r024.ledger24 import fingerprint
from r030 import measured30
from r029 import join29
source=json.loads((player.parent/('takes-'+player.name)/'source.json').read_bytes())
book=json.loads((HERE/'takes.json').read_bytes())
report=dict(checkpoint=book['checkpoint'],refused=[],concurrent=[],controls={})
assert source['checkpoint']==report['checkpoint']


def reject(name,f):
    try:f()
    except ValueError:
        report['refused'].append(name)
        return
    raise AssertionError(name)


def previous(id):
    row=source['takes'][id]
    token=None
    for cfg in row['requests'][:-1]:
        p=reader.chains(**dict(cfg,continuation=dict(cfg['continuation'],after=token)))
        token=p['round024']['join29']['after']
    return dict(row['requests'][-1],continuation=dict(row['requests'][-1]['continuation'],after=token))


def variant(cfg,**edits):
    c=cfg['continuation']
    return dict(cfg,continuation=dict(c,recall=dict(c['recall'],**edits)))


def run(cfg):
    before=fingerprint(cfg)
    p=reader.chains(**cfg)
    reader.verified30(p)
    assert fingerprint(cfg)==before
    r=p['round024']
    return [r['sha256'],r['evidence'],r['join29']['after']['digest']]


sample=next(s for s in book['memoryPairs'] if s['lag']==16)
x,y=map(previous,sample['ids'])
plain=dict(x,continuation=dict(x['continuation'],recall=None))
jobs=[x,y,plain,variant(x,mode='cue-muted'),variant(y,mode='cue-muted')]
answers=list(map(run,jobs))
assert answers[0][0]!=answers[1][0] and answers[3][0]==answers[4][0]
with ThreadPoolExecutor(max_workers=4) as pool:
    parallel=list(pool.map(run,jobs*3))
assert parallel==answers*3 and measured30._active.get() is None
report['concurrent']=parallel
for name,change in (('distance',dict(lag=12)),('event',dict(event=0)),('past-end',dict(event=8)),
                    ('mode',dict(mode='edit')),('unknown',dict(coefficient=10))):
    reject(name,lambda:run(variant(x,**change)))
reject('two recurrent offers',lambda:run(dict(x,repeat=dict(trace=True))))
reject('stroke with recall',lambda:run(dict(x,stroke=dict(mode='passing',event=1))))
reject('schedule with recall',lambda:reader.chains(**x,projection=lambda p:[]))
for label in ('damaged','bit','width','wrong kind','dead','overflow','truncated'):
    bad=deepcopy(x)
    token=bad['continuation']['after']
    body=token['body']
    h=body['history30']
    if label=='damaged':h.pop()
    if label=='bit':h[1]['x'][0]=1
    if label=='width':h[1]['x'].pop()
    if label=='wrong kind':h[1]=True
    if label=='dead':body['closed']=True
    if label=='overflow':h.append(h[1])
    if label=='truncated':h[1]['written'].pop()
    if label!='damaged':token['digest']=fingerprint(body)
    reject(label,lambda:run(bad))
for label in ('rest','wrong score','short'):
    probe=deepcopy(x)
    token=probe['continuation']['after']
    h=token['body']['history30']
    if label=='rest':h[-2]=None
    if label=='wrong score':h[1]['written'][2]+=1
    if label=='short':del h[:6]
    token['digest']=fingerprint(token['body'])
    p=reader.chains(**probe)
    r=p['round024']['measured30']
    assert r['status']=='declined' and r['reference']==answers[2][0]==p['round024']['sha256']
    report['controls'][label]=r['reason']
p=reader.chains(**y)
assert len(p['round024']['join29']['after']['body']['history30'])==16
p['round024']['measured30']['delta']=.9
reject('changed trace',lambda:reader.verified30(p))
assert run(x)==answers[0] and run(y)==answers[1]
(HERE/'guards.json').write_text(json.dumps(report,indent=1)+'\n')
print(len(report['refused']),len(parallel),report['controls'])
