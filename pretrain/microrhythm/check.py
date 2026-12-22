"""Audit measurements, isolated decisions and whole-output consequences."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import os
import sys
import wave
import numpy as np

from build import ROOT, RUN, ENGINE

sys.path.insert(0, str(ENGINE))
os.chdir(ENGINE)
import adapter, gait12, keyaudit, micro, pulse9, substitution15
from types import SimpleNamespace

DATA = ROOT/'local/micro-data'


def read(path):
    return json.loads(path.read_text())


def check_scan():
    audit=read(DATA/'scan-audit.json')
    scan=DATA/'scan.jsonl'
    assert sha256(scan.read_bytes()).hexdigest()==audit['sha256']
    src=read(DATA/'scan-sources.json')
    rows=list(map(json.loads,scan.read_text().splitlines()))
    eligible=[r for r in rows if r['tier']=='core']
    assert len(src)==697 and len(rows)==audit['all']['gestures']
    assert len({s['sha256'] for s in src.values()})==len(src)
    assert all(micro.pivot(r['keys'])==r['pivot'] for r in eligible)
    assert all(src[r['track']]['split']==r['split'] for r in rows)
    assert all(sum(audit[part]['core']['lengths'].values()) == len([r for r in eligible if r['split']==part])
               for part in ('train','dev','test','external'))
    long=[r for r in eligible if len(r['keys'])>=8]
    both=[r for r in long if max(np.diff(r['gaps']))>.01501 and min(np.diff(r['gaps']))<-.01501]
    a=read(RUN/'results.json')['ornament']['descriptive']['long']
    assert len(long)==a['n'] and len(both)==a['has_increase_and_decrease']
    checks=read(DATA/'scan-transients.json')
    return dict(core=len(eligible),by_kind=Counter(r['kind'] for r in eligible),long=len(long),
        reversals=len(both),checks=len(checks),attacks=sum(t['attacks'] for t in checks),
        hits=sum(len(t['confirmed_transients']) for t in checks),
        shifted=sum(len(t['shifted_transients']) for t in checks))


def check_pairs():
    def play(keys,on,mode,arm):
        adapter.ARM=arm
        return gait12.phrase(on,keys,on[-1],np.random.default_rng(122201),bind=True,
                             timing=mode,bpm=100,meter=4,beat=0)
    scales={}
    for width in (1.,.5):
        keys=[60,62,64,65,67]
        on=[.3*j*width for j in range(5)]
        before,after=[play(keys,on,'inegal',a) for a in ('baseline','pairs')]
        assert after['on'][::2]==before['on'][::2]==on[::2]
        assert after['on'][1::2]!=before['on'][1::2]
        scales[width]=[before['on'],after['on']]
        for mode in ['straight','micro']:
            assert play(keys,on,mode,'baseline')==play(keys,on,mode,'pairs')
    for keys,on in [([60,67,72],[0,.3,.6]),([60,62,64],[0,.45,.6]),
                    ([60,62,64,65],[0,.2,.4,.6]),([60,62,60],[0,.3,.6])]:
        assert play(keys,on,'inegal','baseline')==play(keys,on,'inegal','pairs')
    # Retries feed only actual committed contacts back into the prior pulse.
    kb=SimpleNamespace(notes=[])
    engine=pulse9.Player()
    line=[(.5*i,.5*(i+1),60+i) for i in range(5)]
    engine.shape(line,4,95,np.random.default_rng(5),'inegal',4,kb=kb,base=0)
    assert engine.pending and not engine.readback(kb) and engine.n==0
    engine.shape(line,4,95,np.random.default_rng(5),'inegal',4,kb=kb,base=0)
    kb.notes=[dict(hand='R',kind='strand',a=t,m=k) for t,k in [(0,60),(570,61)]]
    confirm=engine.readback(kb)
    assert len(confirm)==1 and confirm[0][1]==570 and engine.n==1
    return scales


def check_ornaments():
    m=micro.read()
    assert m==read(RUN/'timing.json')
    rng=np.random.default_rng(122201)
    held=[r for r in map(json.loads,(DATA/'scan.jsonl').read_text().splitlines())
          if r['tier']=='core' and r['split']=='test']
    output=Counter()
    for r in held:
        keys=r['keys']
        n=len(keys)-1
        # Compare with the real budget only as a post hoc feasibility check.
        g=r['gaps']
        output['total']+=1
        if not .084<np.mean(g)<.21:
            output['outside_total']+=1
            continue
        original=[sum(g)/n]*n
        v=micro.redistribute(m,keys,original,rng,.21)
        assert abs(sum(v)-sum(g))<1e-7
        assert .084-1.e-8<=min(v)<=max(v)<=.2100001
        output['unchanged']+=int(np.allclose(v,original))
        output['floor_gaps']+=sum(t<=.084001 for t in v)
        output['gaps']+=len(v)
    for keys in [[60,62,60],[60,62]*7+[60,59,60,59,60],[60,62]*5]:
        v=micro.redistribute(m,keys,[.128]*(len(keys)-1),rng)
        assert abs(sum(v)-.128*len(v))<1e-7 and min(v) >=.084
        assert np.allclose(micro.shape(m,keys),micro.shape(m,[x+5 for x in keys]))
    assert micro.pivot([60,62,60,59,59,60])==-1
    assert micro.pivot([60,62,64,65])==-1
    return output


def played():
    output={}
    for arm in ['baseline','pairs','ornaments']:
        folder=RUN/arm
        results=read(folder/'checks.json')
        total=Counter()
        for case,r in results.items():
            if not r['passed']:
                total['failed']+=1
                continue
            raw=(folder/(case+'.mid')).read_bytes()
            assert sha256(raw).hexdigest()==r['sha256']
            notes,tempos,q=keyaudit.decode(raw)
            p=read(folder/(case+'.json'))
            assert keyaudit.scan(notes,tempos,q)['passed']
            assert substitution15.verify(notes,tempos,q,p['fingering']['assignments'])
            total.update(complete=1,notes=len(notes),weak=r['checks']['weak'],approaches=r['approaches'])
            attacks={(a,m) for a,b,m,h in notes if h==2}
            for line in p['voicelines']:
                if 'fork' in line:
                    assert all((a,m) in attacks for a,m in zip(line['onsets'],line['keys']))
                    total['forks']+=1
            for rec in p['memory']:
                base=round(q*p['plans'][rec['pass_index']]['start'])
                for a,width,f,step,unequal in rec['timing']['pairs']:
                    if not unequal:
                        continue
                    t=base+round(q*a)
                    u=t+round(q*width*f)
                    pitches={i for i,m in attacks}
                    if t in pitches and u in pitches and t+round(q*width) in pitches:
                        total['endpoint_check_'+str(width)]+=1
        output[arm]=total
    return output


if __name__=='__main__':
    assert __debug__
    checks=dict(source=check_scan(),pairs=check_pairs(),projection=check_ornaments(),emitted=played())
    print(checks)
    (RUN/'checks.json').write_text(json.dumps(checks,indent=2)+'\n')
