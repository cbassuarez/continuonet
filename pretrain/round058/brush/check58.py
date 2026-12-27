"""R058 paired replay with the unchanged R057 transfer and brush checks."""
from pathlib import Path
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from zipfile import ZipFile
import json,sys,traceback
D=Path(__file__).resolve().parent
PRE=D.parents[1]
OLD=PRE/'round057/brush/native'
OUT=PRE.parent/'local/round058/brush'
sys.path.insert(0,str(OLD))
# Isolate the audit from the native player's own verify.inspect.
from importlib.util import module_from_spec,spec_from_file_location
spec=spec_from_file_location('brush57audit',OLD/'verify.py')
audit=module_from_spec(spec)
spec.loader.exec_module(audit)
from capture import ref,sha
PIN='d5529180b4b0b0e9b12eb75e3357b3ffebb27aa7c530ecabc3823406319d53d7'
SEAL='03d361d45d47daa63d533d953294c09a55bb45fe5ce20baef46850a7a48433eb'
def setup():
    old=json.loads(ref.checked(OLD/'results.json',PIN))
    for name,pin in old['code'].items():ref.checked(OLD/name,pin)
    ref.checked(OLD/'PLAN.md',old['plan'])
    base=json.loads(ref.checked(ref.D/'baseline.json',old['baseline']))
    ref.checked(ref.D/'baseline57.py',base['script'])
    scores=ref.load()
    assert len(scores)==len(old['rows'])==len(base['rows'])==24
    assert ref.LOCK==base['lock']==old['panel_lock']
    info=json.loads((D.parent/'candidate.json').read_bytes())
    assert info['parent']==old['archive']==base['archive']==ref.ZIP
    assert info['after_sha256']==SEAL
    player=OUT.parent/info['source']
    sys.path.insert(0,str(PRE/'round033/recognize'))
    import run as fixed33
    pin=fixed33.pins(player,True)
    assert pin['archive']==SEAL and pin['checkpoint']==info['checkpoint']
    with ZipFile(player.with_suffix('.zip')) as archive:
        for file in archive.namelist():
            if not file.endswith('/'):assert (player/file).read_bytes()==archive.read(file)
    fixed33.init(player)
    sys.path.insert(0,str(PRE/'round054/behavior'))
    import read54 as driver
    ref.driver=driver
    sys.path.insert(0,str(player))
    import reader,verify
    assert Path(verify.__file__)==player/'verify.py'
    assert driver.fixed33 is fixed33 and fixed33.CLOCK==750000
    assert reader.chains is reader.round058 and reader.verified56 is reader.verified58
    return scores,old,info
def play(job,stroke):
    import reader
    cfg=deepcopy(job['whole'])
    if stroke:cfg['stroke']=dict(mode='alternate')
    origin=deepcopy(cfg)
    with ref.driver.fixed33.fixed(2*job['width']+1):
        p=reader.chains(**cfg)
    assert cfg==origin and p['round024']['model']=='R058'
    raw=reader.verified58(p)
    item=dict(p=p,cfg=cfg,midi=sha(raw))
    report,hands,notes=audit.inspect(item)
    ledger=reader.performance(p)
    return p,raw,hands,notes,ledger,json.loads(ref.driver.encode(report))
def trial(j,job,prior):
    assert j==prior['index']
    a,x,s,t,doc,ordinary=play(job,False)
    b,y,u,v,got,directed=play(job,True)
    assert ordinary==prior['ordinary'], 'R056 control changed'
    log=b['strokes24']
    assert log['mode']=='alternate' and log['requested'] is None
    assert log['status']=='declined' and log['applied']==0
    assert log['reference']==log['sha256']==ordinary['midi']
    assert log['source_evidence']==a['round024']['evidence']
    assert x==y and s==u and t==v and ordinary==directed
    assert ref.driver.encode(doc)==ref.driver.encode(got)
    for key in ('structure','bass','voicelines','trajectory','registration','actions','fingering','mr09','temperament'):
        assert ref.driver.encode(a[key])==ref.driver.encode(b[key]),key
    assert [(r['slot'],r['event']) for r in log['declines']]==[(i,s['event']) for i,s in enumerate(a['structure'])]
    vetoes=[r['reason'] for r in log['declines']]
    assert vetoes==prior['first_vetoes']
    end=a['round024'].get('performance54')
    assert end==b['round024'].get('performance54')
    spread=(end or {}).get('ending',{}).get('mode')=='spread'
    assert spread==bool(prior['end_change'])
    terminal=[n for n in u if n['tick']>=23040 and n['track']==2]
    if spread:
        assert terminal==prior['end_change']['original']
        assert end['reference']==prior['directed']['midi']
    return dict(index=j,line=job['line'],meter=job['whole']['meter'],instrument=job['whole']['instrument'],
            status='verified',source=ordinary['midi'],old_decline=prior['directed']['midi'],decline=directed['midi'],
            hands=ordinary['hands'],contacts=ordinary['contacts'],ledger=ref.driver.fp(doc),vetoes=Counter(vetoes),
            restored=spread,final=terminal if spread else None,marks=len(ordinary['marks']),binds=len(ordinary['binds']),
            joins=len(ordinary['joins']),sweeps=len(directed['sweeps']))
def main():
    scores,old,info=setup()
    output=[]
    for j,(job,prior) in enumerate(zip(scores,old['rows'],strict=True)):
        try:r=trial(j,job,prior)
        except Exception:r=dict(index=j,status='failed',why=traceback.format_exc()[-900:])
        output.append(r)
        print(j,r['status'],r.get('why',''),flush=True)
    ok=[r for r in output if r['status']=='verified']
    summary=dict(pairs=len(output),verified=len(ok),restored=[r['index'] for r in ok if r['restored']],
        changed=[r['index'] for r in ok if r['old_decline']!=r['decline']],
        slots=sum((Counter(r['vetoes']) for r in ok),Counter()),
        **{k:sum(r[k] for r in ok) for k in ('contacts','marks','binds','joins','sweeps')})
    print(summary,flush=True)
    ref.save(D/'results.json',dict(archive=info,prior=PIN,panel_lock=ref.LOCK,plan=sha((D/'PLAN.md').read_bytes()),
            script=sha(Path(__file__).read_bytes()),summary=summary,rows=output))
    assert len(ok)==24 and summary['restored']==summary['changed']==old['totals']['lost_spread']
if __name__=='__main__':main()
