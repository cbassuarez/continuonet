"""Archive per-design outcomes and exact first-choice flips. No extra learning."""
from pathlib import Path
from hashlib import sha256
import json
D=Path(__file__).resolve().parent
P=D.parent
L=D.parents[2]/'local/round045/precision'
def sha(p):return sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
arms=['fp32','fp16','w8','g8','w8g8','w8g8_plain','w4g4']
source=read(P/'learn/metrics.json')
split=read(P/'learn/split.json')
inc=source['int8']
ref=source['context']['held']
reports={}
for arm in arms:
    a=read(L/(arm+'-report.json'))
    assert a['script']==sha(D/'train.py') and a['steps']==560
    assert a['sha256']==sha(L/(arm+'.json'))
    assert a['epoch']==min(range(1,41),key=lambda n:a['curves'][n-1][1])
    if arm=='fp32':
        order=a['order']
        assert a['sha256']==source['file']['sha256']
        for k in ('fit','held','dev','groups','unseen_features'):
            assert a['master'][k]==source['context'][k] and a['export'][k]==inc[k]
    assert a['order']==order
    a.pop('order');a.pop('curves');a.pop('script')
    y=a['export']['held']
    a['within_budget']=y['top']>=ref['top']-.01 and y['loss']<=ref['loss']+.03
    a['groups_with_higher_loss']=[k for k,b in a['export']['groups'].items() if b['loss']>inc['groups'][k]['loss']]
    print(arm,a['groups_with_higher_loss'],a['within_budget'])
    reports[arm]=a
report=dict(training=sha(D/'train.py'),fit=source['method'],features=source['features'],input=split['digest'],
            order=order,source=source['source'],controls={k:source[k]['held'] for k in ('shuffled','local','levels4')},
            arms=reports)
(D/'results.json').write_text(json.dumps(report,indent=1)+'\n')
