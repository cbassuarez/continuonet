"""Additional unmodified fresh-panel baseline and independent no-target controls."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from bench import HERE,OUT,pin,panels,m,g,reader,keyaudit,attempt,pair,json,pickle,gzip,sha256,time,patch


def fingerprint(x):
    if 'declined' in x:return x['declined']
    return x['p']['round024']['evidence']


def repeat():
    # bench already repeats all prospective searches and declines. Recheck every
    # other fresh job here to verify identity beyond MIDI and plan-code control.
    label,items,_=next(panels())
    rows=[]
    for i,item in enumerate(items):
        path=OUT/(label+'-'+str(i)+'.pkl.gz')
        saved=pickle.loads(gzip.decompress(path.read_bytes()))
        assert saved['pin']==pin and saved['item']==item
        rec=saved['result']
        if rec['offers'] or 'declined' in rec['new']:
            assert rec['old'] is not rec['new']
            baseline=rec['old']
        else:
            baseline=attempt(item['cfg'])
            assert fingerprint(baseline)==fingerprint(rec['old'])
        assert ('prepare29' in rec['new'].get('p',{}).get('round024',{}))==(
              fingerprint(baseline)!=fingerprint(rec['new']))
        rows.append([fingerprint(baseline),fingerprint(rec['new'])])
        if i%24==0:print('fresh independent',i,flush=True)
    return dict(requests=len(rows),different=[i for i,(x,y) in enumerate(rows) if x!=y],
                fingerprints=sha256(json.dumps(rows).encode()).hexdigest())


def controls():
    # Simulate only the caller's selection. Reader owns the guard for explicit
    # studies, even an empty cadence study with the same internal representation.
    winner=list(panels())[-1][1][0]['cfg']
    new=dict(winner,text='C3*2 F2:6*2 | Ab2:6*2 G2:85n3*2')
    tonic=dict(winner,text='C3*2 F2:6*2 | G2:85n3*2 C3*2')
    probes={
        'sixth':new,'tonic':tonic,'marks':dict(winner,clauses=(4,)),
        'study':dict(winner,study={'mode':'cadence'}),'disabled':dict(winner,anticipate=False),
        'lead_clock':dict(winner,lead='auto',match_clock=True),
        'supplied_clock':dict(winner,clock33=[800000]*13),
        'remember':dict(winner,remember={}),
        'single_final':dict(winner,passes=1,finish=None),
    }
    result={}
    for name,cfg in probes.items():
        print(name,flush=True)
        try:
            r=pair(cfg,None)
        except ValueError as exc:
            assert name in ('lead_clock','supplied_clock')
            try:attempt(cfg)
            except ValueError as baseline:
                assert str(baseline)==str(exc)
                result[name]=dict(blocked_before_planning=str(exc))
                continue
            raise
        reference=attempt(cfg)
        assert not r['offers'] and fingerprint(reference)==fingerprint(r['new'])
        result[name]=dict(planner=r['calls'],reference=fingerprint(reference),
                          midi=reference.get('midi'),decline=reference.get('declined'))
    # An exception from the inherited planner must restore its native guard.
    base=attempt(winner)['p']
    p=dict(base,round022=base['round024'])
    def fail(*args):
        assert g.prove is not m._PROVE
        raise RuntimeError('intentional')
    with patch.object(m,'_NATIVE',fail):
        try:m.plan(p,dict(config=dict(round022={'mode':'cadence'})),None)
        except RuntimeError as exc:assert str(exc)=='intentional'
        else:raise AssertionError('Native failure swallowed')
    assert g.prove is m._PROVE
    return result


if __name__=='__main__':
    control=controls()
    print('controls',list(control),flush=True)
    data=dict(controls=control,guard_restored=True,independent=repeat())
    print(data['independent'])
    (HERE/'replay.json').write_text(json.dumps(data,sort_keys=True,indent=2)+'\n')
