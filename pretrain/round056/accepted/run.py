"""Replay the complete delivered-seed panel and compare ordered fingerprints to R055."""
from pathlib import Path
from collections import Counter
from types import SimpleNamespace
import json,sys,os,zipfile,math,traceback
D=Path(__file__).resolve().parent
ROOT=D.parents[2]
OUT=ROOT/'local/round056/accepted'
PRIOR=ROOT/'local/round055/accepted'
OLD=ROOT/'pretrain/round055/accepted'
sys.path.insert(0,str(ROOT/'pretrain/round054/accepted'))
from check import projection,audit,write
from reference import fixtures

PINS={'results.json':'fa4fce306565f9fabdcd680f9e4805ed097031bd189b16a3a594f50333651b4f',
      'direct.json':'121f4742c03b00b70374b8d221164e97d5de0af053aba189fb74debf81f00961',
      'bridge.json':'1d8823410c2729b25f859b424f13517daeec8ba9a8dbeb72db469274a291067e'}

def read(name):
    raw=((OLD if name=='results.json' else PRIOR)/name).read_bytes()
    assert audit.hash_bytes(raw)==PINS[name]
    return json.loads(raw)

def sequence(rows):
    return audit.digest([('requests' if i<175 else 'repertoire',r['seed'],r.get('sha256'),r.get('ledger'))
                         for i,r in enumerate(rows)])

def install(candidate,prior):
    root=OUT.parent/candidate['source']
    path=root.with_suffix('.zip')
    assert path.stat().st_size==candidate['size'] and audit.hash_bytes(path.read_bytes())==candidate['after_sha256']
    filename='r056/manifest.json'
    with zipfile.ZipFile(path) as z:
        m=json.loads(z.read(filename))
        names=set(m['files'])|{filename}
        assert m['entry']=='reader.round056' and m['parent_zip']==candidate['parent']==prior['player']['archive']
        assert m['sha256']==audit.digest(m['files'])==candidate['checkpoint']
        assert root.name=='player-'+m['sha256'][:12]
        assert names==set(z.namelist()) and len(names)==len(z.infolist())==candidate['files']
        assert names=={f.relative_to(root).as_posix() for f in root.rglob('*')
                       if f.is_file() and '__pycache__' not in f.parts}
        for name in names:
            raw=z.read(name)
            assert raw==(root/name).read_bytes()
            if name!=filename:assert audit.hash_bytes(raw)==m['files'][name]
    os.chdir(root)
    sys.path.insert(0,str(root))
    import reader,record,keyaudit,adapter
    assert all(Path(v.__file__).parent==root for v in (reader,record,keyaudit,adapter))
    assert reader.chains is reader.continuo is reader.round056 is reader.round055
    assert reader.verified56 is reader.verified55 is reader.verified25
    audit.reader,audit.record,audit.keyaudit=reader,record,keyaudit
    return dict(model=m['sha256'],archive=candidate['after_sha256'],members=len(names))

def legal(p,expected):
    import substitution15,mr09
    midi=audit.reader.verified56(p)
    doc=audit.reader.performance(p)
    trace=p['round024']
    notes,tempo,q=raw=audit.keyaudit.decode(midi)
    assert expected==p['seed'] and trace['model']=='R056'
    assert trace['sha256']==audit.hash_bytes(midi)==doc['midi'],'archive identity'
    assert q==960 and list(tempo)==[tuple(v) for v in doc['tempo']],'clock'
    assert notes==sorted((n['start'],n['stop'],n['pitch'],n['track']) for n in doc['contacts']),'contacts'
    assert notes==sorted((n['tick'],n['end'],n['pitch'],n['track']) for n in p['fingering']['assignments'])
    assert notes==sorted((round(n['on']*q),round(n['end']*q),n['m'],0 if n['bass'] else
                         2 if n['hand']=='R' else 1) for n in p['actions'])
    assert audit.keyaudit.scan(*raw)['passed'],'keyboard'
    assert substitution15.verify(*raw,p['fingering']['assignments']),'finger'
    assert mr09.verify(p,raw)==p['mr09']['joined'],'commitment'
    return dict(sha256=doc['midi'],ledger=audit.hash_bytes(audit.stable(doc)),
        intent=trace.get('performance54',{}).get('status','none'),mode=trace['mode'],
        contacts=len(doc['contacts']),seed=p['seed'],meter=p.get('time_signature'))

def native(cases,script,before):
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
            info.update(legal(p,old['seed']))
            if i<175:info['projection']=projection(p,script,dict(cfg,**case['post_edits']))
            info.update(changed=info['sha256']!=old['sha256'],ledger_changed=info['ledger']!=old['ledger'],
                delta=info['contacts']-old['contacts'])
            assert info['mode']==old['mode']
        except Exception:
            info['issues'].append(traceback.format_exc()[-550:])
        if info.get('changed') or info['issues'] and i<4:print('native',i,info['issues'],flush=True)
        if (i+1)%40==0:print('native',i+1,flush=True)
    return results

def schedule(ans):
    assert math.isfinite(ans['length']) and ans['length']>0
    bass=ans['bass']
    assert bass and bass[0]==0 and all(t<u for t,u in zip(bass,bass[1:]+[ans['length']]))
    previous={}
    for m,t,u,reg in sorted(ans['notes'],key=lambda n:n[1]):
        assert 0<=m<=127 and 0<=t<u<=ans['length']+1e-8 and type(reg)==int,(m,t,u,ans['length'])
        assert t>=previous.get(m,0)-1e-8,('duplicate key',m,t,previous.get(m))
        previous[m]=u

def bridge(script,cases,palette,prior,reference,direct):
    captured=[]
    def capture(**kwargs):
        p=audit.reader.chains(**kwargs)
        captured.append(p)
        return p
    # Observe the one complete, unedited source before the checkout's hand/rest edits.
    script['reader']=SimpleNamespace(chains=capture)
    rows=[]
    for i,((group,label,cfg,exp),old) in enumerate(zip(audit.bridge_cases(cases,palette),reference,strict=True)):
        audit.trim()
        captured.clear()
        info=dict(i=i,group=group,label=label,seed=exp['seed'],prior=old['response'],issues=[])
        rows.append(info)
        try:
            assert old['label']==label and old['group']==group and old['i']==i
            assert old['seed']==cfg['seed']==exp['seed'] and cfg['tries']==1
            flags=script['readable'](cfg['text']+' '+(cfg.get('finish') or ''),cfg['key'])
            assert all(flags) and flags==exp.get('flags',flags)
            ans=json.loads(script['realize'](json.dumps(cfg)))
            assert 'error' not in ans and ans['seed']==cfg['seed'],ans.get('error')
            assert len(captured)==1
            src=legal(captured[0],ans['seed'])
            info.update(response=audit.digest(ans),sha256=ans['sha256'],notes=len(ans['notes']),
                ledger=src['ledger'],contacts=src['contacts'],changed=audit.digest(ans)!=old['response'],
                midi_changed=ans['sha256']!=old['sha256'])
            assert src['sha256']==ans['sha256']
            assert projection(captured[0],script,cfg)==info['response']
            if group=='requests':
                assert all(direct[i][k]==info[k] for k in ('seed','sha256','ledger'))
                assert direct[i]['projection']==info['response'] and len(ans['bass'])==exp['events']
            schedule(ans)
        except Exception:
            info['issues'].append(traceback.format_exc()[-550:])
        if info.get('changed') or info['issues'] and i<4:print('bridge',i,label,info['issues'],flush=True)
        if (i+1)%50==0:print('bridge',i+1,sum(bool(r['issues']) for r in rows),'issues',flush=True)
    captured.clear()
    bad=dict(palette[0]['config'],text='C3*1 G2:22*2 C3:53*1')
    flags=script['readable'](bad['text'],bad['key'])
    invalid=json.loads(script['realize'](json.dumps(bad)))
    assert flags==[True,False,True] and invalid==prior['bridge']['invalid'] and not captured
    return rows,invalid

def main():
    assert __debug__ and sys.dont_write_bytecode
    prior=read('results.json')
    before=read('direct.json')
    ref=read('bridge.json')
    assert prior['passed'] and len(before)==185 and len(ref)==220
    assert sequence(before)==prior['direct']['after'] and audit.digest([r['response'] for r in ref])==prior['bridge']['after']
    cases,palette=fixtures()
    meta=(D.parent/'candidate.json').read_bytes()
    candidate=json.loads(meta)
    package=install(candidate,prior)
    script={}
    assert audit.FILES['bridge'][1]==prior['adapter']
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
    output=dict(player=package,prior=prior['player'],pins=PINS,failures=failures,adapter=prior['adapter'],
        candidate=audit.hash_bytes(meta),driver=audit.hash_bytes(Path(__file__).read_bytes()),
        direct=dict(n=len(direct),contacts=sum(r.get('contacts',0) for r in direct),
                    before=prior['direct']['after'],after=sequence(direct),
                    changed=[r['i'] for r in direct if r.get('changed')],
                    changed_ledger=[r['i'] for r in direct if r.get('ledger_changed')],
                    status=Counter(r.get('intent','failure') for r in direct)),
        bridge=dict(n=len(answers),before=prior['bridge']['after'],groups=Counter(r['group'] for r in answers),
                    after=audit.digest([r.get('response') for r in answers]),invalid=invalid,
                    notes=sum(r.get('notes',0) for r in answers),
                    changed=[r['i'] for r in answers if r.get('changed')],
                    changed_midi=[r['i'] for r in answers if r.get('midi_changed')]))
    output['passed']=not failures
    write(D/'results.json',output)
    print(output['direct'],output['bridge'],failures[:3],flush=True)
    assert output['passed']

if __name__=='__main__':main()
