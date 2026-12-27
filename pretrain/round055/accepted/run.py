"""Replay delivered seeds once on the R055 archive against saved R054 fingerprints."""
from collections import Counter
from pathlib import Path
import json,sys

D=Path(__file__).resolve().parent
ROOT=D.parents[2]
OUT=ROOT/'local/round055/accepted'
PRIOR=ROOT/'local/round054/accepted'
OLD=ROOT/'pretrain/round054/accepted'
sys.path.insert(0,str(OLD))
from check import projection,audit,write
from reference import fixtures
from round054.accepted.adapter import run as bridge

PINS={'results.json':'e11fed6b2e4ee5c4c861a15a6cc706299e27b2ded920cda435fa2e7b1cadf409',
      'direct.json':'f34174f0b90013698bca3f8dd2ca876914bd767f9f920e88279eec58350e71f2',
      'bridge.json':'be6363e37ce30b261b053726636a1ca9e42bcfc35190c613237887a2508de636'}
def read(name):
    raw=((OLD if name=='results.json' else PRIOR)/name).read_bytes()
    assert audit.hash_bytes(raw)==PINS[name]
    return json.loads(raw)

def sequence(rows):
    return audit.digest([('requests' if i<175 else 'repertoire',r['seed'],r.get('sha256'),r.get('ledger'))
                         for i,r in enumerate(rows)])

def native(cases,script,before):
    import substitution15
    results=[]
    for i,((case,expected),old) in enumerate(zip(cases,before,strict=True)):
        audit.trim()
        cfg=case['config']
        info=dict(i=i,label=case['label'],seed=expected['seed'],issues=[])
        results.append(info)
        try:
            assert cfg['seed']==old['seed']==expected['seed'] and case['tries']==1
            assert case['label']==old['label'] and i==old['i']
            p=audit.reader.chains(**cfg)
            midi=audit.reader.verified55(p)
            doc=audit.reader.performance(p)
            trace=p['round024']
            info.update(sha256=audit.hash_bytes(midi),ledger=audit.hash_bytes(audit.stable(doc)),
                        intent=trace.get('performance54',{}).get('status','none'),
                        mode=trace['mode'],contacts=len(doc['contacts']),seed=p['seed'])
            assert trace['model']=='R055' and trace['sha256']==info['sha256']==doc['midi'],'archive identity'
            notes,tempo,q=raw=audit.keyaudit.decode(midi)
            assert q==960 and list(tempo)==[tuple(v) for v in doc['tempo']],'clock'
            assert notes==sorted((n['start'],n['stop'],n['pitch'],n['track']) for n in doc['contacts']),'contacts'
            assert audit.keyaudit.scan(*raw)['passed'],'keyboard'
            assert substitution15.verify(*raw,p['fingering']['assignments']),'finger'
            if i<175:info['projection']=projection(p,script,dict(cfg,**case['post_edits']))
            info.update(changed=info['sha256']!=old['sha256'],ledger_changed=info['ledger']!=old['ledger'])
            info['issues'].extend(k for k in ('sha256','ledger','mode','intent','seed','contacts','projection')
                                  if info.get(k)!=old.get(k))
        except Exception as e:
            info['issues'].append(repr(e)[:320])
        if info['issues']:print('native',i,info['issues'],flush=True)
        if (i+1)%40==0:print('native',i+1,flush=True)
    return results

NAME='player-f064816d40a2'
ZIP='95d31be01ff55228a41f21bf22d17be493f66c6fa055c0afc652a1912dc9f91e'

def player(root,parent):
    # R054 recorded its sealed archive in accepted/results.json.
    import os,zipfile
    filename='r055/manifest.json'
    with zipfile.ZipFile(root.with_suffix('.zip')) as z:
        header=json.loads(z.read(filename))
        assert header['entry']=='reader.round055' and header['parent_zip']==parent
        names=set(header['files'])|{filename}
        assert names==set(z.namelist()) and len(names)==len(z.infolist())
        assert audit.digest(header['files'])==header['sha256'] and NAME=='player-'+header['sha256'][:12]
        assert names=={f.relative_to(root).as_posix() for f in root.rglob('*')
                       if f.is_file() and '__pycache__' not in f.parts}
        for name in names:
            raw=z.read(name)
            assert raw==(root/name).read_bytes()
            if name!=filename:assert audit.hash_bytes(raw)==header['files'][name]
    os.chdir(root)
    sys.path.insert(0,str(root))
    import reader,record,keyaudit,adapter
    assert Path(adapter.__file__).parent==root
    assert Path(reader.__file__).parent==root
    assert reader.chains is reader.continuo is reader.round055 is reader.round054
    assert reader.verified55 is reader.verified54 is reader.verified25
    audit.reader,audit.record,audit.keyaudit=reader,record,keyaudit
    return dict(model=header['sha256'],archive=ZIP,members=len(names))

def main():
    prior=read('results.json')
    before=read('direct.json')
    ref=[r['response'] for r in read('bridge.json')]
    assert prior['passed'] and len(before)==185 and len(ref)==220
    assert sequence(before)==prior['direct']['after'] and audit.digest(ref)==prior['bridge']['after']
    cases,palette=fixtures()
    cases=[(case,dict(r,sha256=old['sha256'])) for (case,r),old in zip(cases,before,strict=True)]
    seal=ROOT/'local/round055'/NAME
    assert audit.hash_bytes(seal.with_suffix('.zip').read_bytes())==ZIP
    package=player(seal,prior['player']['archive'])
    script={}
    exec(compile(audit.source('bridge'),'bridge.py','exec'),script)
    assert script['reader'] is audit.reader
    OUT.mkdir(exist_ok=True,parents=True)
    direct=native(cases,script,before)
    write(OUT/'direct.json',direct)
    answers,invalid=bridge(script,cases,palette,prior,ref,direct)
    write(OUT/'bridge.json',answers)
    assert len(answers)==220
    failures=[dict(source=n,i=r['i'],label=r['label'],issues=r['issues']) for n,rs in [('native',direct),('bridge',answers)]
              for r in rs if r['issues']]
    output=dict(player=package,prior=prior['player'],pins=PINS,failures=failures,adapter=prior['pins']['bridge'],
        direct=dict(n=len(direct),contacts=sum(r.get('contacts',0) for r in direct),
                    before=prior['direct']['after'],after=sequence(direct),
                    status=Counter(r.get('intent','failure') for r in direct)),
        bridge=dict(n=len(answers),before=prior['bridge']['after'],groups=Counter(r['group'] for r in answers),
                    after=audit.digest([r.get('response') for r in answers]),invalid=invalid))
    output['passed']=not failures and all(output[k]['before']==output[k]['after'] for k in ('direct','bridge'))
    write(D/'results.json',output)
    print(output['direct'],output['bridge'],failures[:5],flush=True)
    assert output['passed']

if __name__=='__main__':main()
