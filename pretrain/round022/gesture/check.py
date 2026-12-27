"""Independent artifact and complete R021 playback checks. No generated music is checked in."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
import os
import shutil
import sys
import tempfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
TRIAL=ROOT/'local/pretrain/round-021/trial'
OUT=ROOT/'local/round022/gesture'
SEEDS=(71102,71103,71104,71105,71106,71107,71108,71109)
PHRASES={
    'short': ('C3*4 | F3*4 | G3*4 | C3*4','C',4,78,1),
    'ground': ('C3*3 | A2*3 | F2*3 | G2*3','C',3,88,3),
    # Additional transfer probe after every successful original ground rejected a sweep.
    'short_twice': ('C3*4 | F3*4 | G3*4 | C3*4','C',4,78,2),
    'major': ('C3*2 F2:6*2 | Ab2:763*2 G2:85n3*2','Cm',4,76,1),
    'minor': ('C3*2 F2:6*2 | Ab2:763*2 G2:853*2','Cm',4,76,1),
    'brief': ('C3*1','C',4,180,1),
}


def sha(raw):
    return sha256(raw).hexdigest()


def config(case, seed):
    text,key,meter,bpm,passes=PHRASES[case]
    return dict(config=dict(text=text,key=key,meter=meter,bpm=bpm,passes=passes,
                            seed=seed,timing='micro' if key=='Cm' else 'auto',closing='key',
                            instrument='harpsichord',cadences='mr09'),
                style='unspecified',placement='free',study='')


def parameter_checks(g):
    x=g.load()
    assert not x['automatic'] and not all(x['gates'].values())
    assert x['plan']==sha((HERE/'PLAN.md').read_bytes())
    assert x['training']==[1,2,3] and x['support']['up']==661 and x['support']['down']==6
    # Frozen artifact predictions for a physically changed prior versus identical history.
    def probe(old):
        features=g.describe([60,64,67],43,2.,.72,False,old)
        return g.probabilities(features,x['model']['choice'])
    a,b=probe(('up',.12)),probe(('compact',.012))
    assert abs(sum(a)-1)<1e-12 and a==probe(('up',.12)) and a!=b
    assert g.opening([60,64,67],[0.,.007,.09])[0]=='irregular'
    assert g.opening([67,64,60],[0.,.02,.04])[0]=='compact'
    assert g.opening([67,64,60],[0.,.03,.09])[0]=='down'
    return dict(up=a,compact=b)


def verify(g, p, mode):
    import assess10,keyaudit,legacy06,mr09,substitution15,validate06
    base=deepcopy(p)
    source=legacy06.encode(p)
    q=g.apply(p,mode)
    assert p==base, 'modified source'
    info=q['gesture22']
    blob=assess10.encode(q)
    ns,tempo,ppq=decoded=keyaudit.decode(blob)
    old,tm,baseq=keyaudit.decode(source)
    assert ppq==baseq==960 and tempo==tm
    assert info['sha256']==sha(blob) and info['reference']==sha(source)
    assert info['applied']==int(source!=blob)
    assert mode not in ('off','learned') or not info['applied']
    assert [r for r in old if r[3]!=2]==[r for r in ns if r[3]!=2]
    assert q['expanded']==p['expanded'] and q['registration']==p['registration']
    assert q['voicelines']==p['voicelines'] and q['mr09']==p['mr09']
    assert substitution15.verify(*decoded,q['fingering']['assignments'])
    report=dict(digest=info['sha256'],applied=info['applied'],events=len(ns),
                eligible=len(info['profiles']),declines=Counter(v['reason'] for v in info['declines']))
    if not info['applied']:
        return report
    legacy06._check(q,blob,q['mr06']['exercise'],{})
    mr09.verify(q,decoded)
    audit=validate06.validate(q['mr06']['exercise'],q,blob,{})
    assert not audit['summary']['weak'] and not audit['summary']['hard']
    assert not audit['motions'].get('hammer_pairs') and not audit['motions'].get('no_fingering')
    assert not audit['motions'].get('cadential_gaps')
    assert not audit['literal']['misses']
    diff=sorted(set(old)^set(ns))
    tick=keyaudit.clock(tempo)
    report.update(first_ms=round(tick(diff[0][0])/(ppq*1000),3),
                  slot=info['changes'][0]['slot'],notes=info['changes'][0]['pitches'])
    changes=report['notes']
    if mode in ('up','down'):
        assert sorted(r[1:] for r in old)==sorted(r[1:] for r in ns)
        assert changes==sorted(changes, reverse=mode=='down')
    if mode=='rasgueado':
        assert len(ns)==len(old)+3
        assert changes[:3]==changes[3:][::-1]==sorted(changes[:3],reverse=True)
        assert not (Counter(r[1:] for r in old)-Counter(r[1:] for r in ns))
    return report


def main():
    if not __debug__:
        raise ValueError('Verification needs assertions')
    OUT.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        # Exercise the exact two-file delivery from a private copy.
        for name in ('gesture22.py','gesture22.json'):
            shutil.copyfile(HERE/name,Path(tmp)/name)
        sys.path[:0]=[tmp,str(TRIAL/'mr06'),str(TRIAL)]
        os.chdir(TRIAL)
        import perform,gesture22 as g
        assert Path(g.__file__).parent==Path(tmp)
        params=parameter_checks(g)
        cases=[]
        for case in PHRASES:
            for seed in SEEDS:
                job=config(case,seed)
                row=dict(case=case,seed=seed)
                cases.append(row)
                try:
                    p=perform.respond(job)
                except (ValueError,AssertionError,RuntimeError) as exc:
                    row['rejected']=str(exc)[:240]
                    continue
                row['modes']={m:verify(g,p,m) for m in g.MODES}
                if case=='brief':
                    assert all(not m['applied'] for m in row['modes'].values())
                if case=='short' and seed==71102:
                    assert not row['modes']['up']['applied']  # Existing committed D’Anglebert grip.
                if case=='short' and seed==71104:
                    sig={row['modes'][m]['digest'] for m in ('up','down','rasgueado','off')}
                    assert len(sig)==4
                    for style in g.STYLES:
                        q=g.apply(p,'up',seed=seed,style=style)
                        assert q['gesture22']['sha256']==row['modes']['up']['digest']
                    changed=deepcopy(p)
                    changed['actions'][0]['end']-=.125
                    for subject,mode in ((changed,'up'),(p,'unknown'),(q,'up')):
                        try:
                            g.apply(subject,mode)
                        except ValueError:
                            continue
                        raise AssertionError('unsafe input accepted')
        summary={}
        for case in PHRASES:
            matched=[c['modes'] for c in cases if c['case']==case and 'modes' in c]
            summary[case]=dict(accepted=len(matched),rejected=len(SEEDS)-len(matched),
                               applied={m:sum(d[m]['applied'] for d in matched) for m in g.MODES})
        print(summary,flush=True)
        assert summary['short']['applied']['up'] and summary['ground']['accepted']
        assert summary['brief']['accepted']
        report=dict(parameters=params,summary=summary, cases=cases, hashes={
            name:sha((HERE/name).read_bytes()) for name in ('check.py','gesture22.py','gesture22.json')},
            trial={name:sha((TRIAL/name).read_bytes()) for name in
            ('mr06/perform.py','mr06/mr09.py','mr06/validate06.py','legacy06.py','verify34.py')})
        (HERE/'checks.json').write_text(json.dumps(report,indent=1,sort_keys=True,allow_nan=False)+'\n')


if __name__=='__main__':
    main()
