"""Fixed-seed, in-memory R024 test for the optional R025 gate. No updates to the player."""
from collections import Counter
from contextlib import contextmanager
from hashlib import sha256
import inspect
import json
import os
from pathlib import Path
import sys
from textwrap import dedent
from unittest.mock import patch
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OUT=ROOT/'local/round025/returns'
PLAYER=ROOT/'local/round024/player-5ac06f1b0ab5'
PIN='eb15073f70240e9854148bc2e1d12b3d3cf308281dba4bc39ab5de2baed9056b'
sys.path.insert(0,str(HERE.parent))
from returns import echo25


def boot():
    if sha256(PLAYER.with_suffix('.zip').read_bytes()).hexdigest()!=PIN:
        raise ValueError('Unexpected parent archive')
    files=json.loads((PLAYER/'r024/manifest.json').read_bytes())['files']
    assert all(sha256((PLAYER/file).read_bytes()).hexdigest()==tag for file,tag in files.items())
    os.chdir(PLAYER)
    sys.path.insert(0,str(PLAYER))


@contextmanager
def hook():
    import voice20
    text=dedent(inspect.getsource(voice20.Player.decide14))
    line='    import priority_runtime as placement'
    assert text.count(line)==1
    text=text.replace(line,'    z=echo25.adjust(self,i,head,z)\n'+line)
    # The function is compiled outside the class body. Keep the inherited method resolution.
    ns=dict(vars(voice20),echo25=echo25,voice20=voice20)
    exec(text.replace('super()','super(voice20.Player,self)'),ns)
    with patch.object(voice20.Player,'decide14',ns['decide14']):
        yield


def config(case,seed):
    text,bpm={
        'long':('C3*2 E3*2 | A2*2 D3*2 | F2*2 A2*2 | D3*2 G2*2',78),
        'steps':('C3 D3 E3 F3 | E3 D3 C3 D3',68),
    }[case]
    return dict(text=text,bpm=bpm,key='C',meter='2/2',seed=seed,instrument='harpsichord',
                school='continuo',passes=3,finish='C3*4')


def trial(cfg,repeat):
    import reader
    try:
        with echo25.policy(repeat):
            p=reader.chains(**cfg)
    except reader.NoReading as err:
        return None,dict(refused=[s.get('stage') for s in err.args[1]])
    try:
        report=echo25.verify(p,repeat)
    except ValueError as err:
        return None,dict(refused=['echo',str(err)])
    midi=reader.verified24(p)
    assert not p['counterpoint']['parallels'] and not p['counterpoint']['unprepared']
    return p,dict(sha256=sha256(midi).hexdigest(),echo=report)


def gates(p):
    """Bound possible crossings conservatively using the actual rounded gate probabilities."""
    for v in p['voicelines']:
        for r in v.get('echo25',()):
            noise=np.random.default_rng([p['seed'],v['slot'],14001]).gumbel(size=3)
            prob=np.array(v['entry_probs'])
            # MR04 may replace an ornament with a plain key *after* this draw.
            k,=[n['chosen'] for n in v['priority05'] if n['head']==1]
            # Include every ambiguous rounding case. Clamp only lower bounds.
            lo=np.log(np.maximum(1e-300,prob-.000006))+noise
            hi=np.log(prob+.000006)+noise
            assert hi[k]>=max(lo)
            step=r['prediction']['delta_logit']/2
            shift=np.array([0.,-step,step])
            possible=any(hi[l]+shift[l]>=lo[k]+shift[k] for l in range(3) if k!=l)
            yield r['event'],r['lag'],possible


def compare(a,b,event):
    import reader,keyaudit
    def record(p):
        assert not reader.performance(p)['summary']['physical']['unresolved_exact']
        notes,tempo,ppq=keyaudit.decode(reader.verified24(p))
        cut=round(p['bass'][event][1]*ppq)
        end=round(p['bass'][event+1][1]*ppq)
        ts=keyaudit.clock(tempo)
        return dict(prefix=[(t,min(u,cut),m,h) for t,u,m,h in notes if t<cut],
            complete_prior=[x for x in notes if x[0]<cut],
            fingers=[r for r in p['fingering']['assignments'] if r['tick']<cut],
            clock=[(t,value) for t,value in tempo if t<=cut],tempo=tempo,
            left=[n for n in notes if n[3]!=2],
            left_fingers=[n for n in p['fingering']['assignments'] if n['track']!=2],
            grips=[s['voicing'] for s in p['structure']],omit=p['round024']['omit'],
            registration=p['registration'],bass=p['bass'],seed=p['seed'],
            before=[s['voicing'] for s in p['structure'] if s['event']<=event],
            attacks=[(t-cut,m,round((ts(t)-ts(cut))/(1000*ppq),3))
                     for t,u,m,h in notes if h==2 and cut<=t<end])
    x,y=map(record,(a,b))
    d={k:x[k]==y[k] for k in x}
    d.update(distinct=len(set(x['attacks'])^set(y['attacks'])),target=[x['attacks'],y['attacks']])
    return d


def pair(cfg,event,lag,baseline,possible,locked=False):
    import reader
    item=dict(event=event,lag=lag,possible=possible,locked=locked)
    a,item['hidden']=trial(cfg,dict(event=event,lag=lag,hide=True))
    assert a and reader.verified24(a)==reader.verified24(baseline)
    assert a['fingering']==baseline['fingering']
    assert item['hidden']['echo']['status']=='hidden'
    b,item['visible']=trial(cfg,dict(event=event,lag=lag))
    if b is None:
        return item
    changed=item['changed']=reader.verified24(a)!=reader.verified24(b)
    same=item['comparison']=compare(a,b,event)
    if not possible:
        assert not changed
    if item['visible']['echo']['status']=='offered':
        x=item['hidden']['echo']['rows'][0]
        y=item['visible']['echo']['rows'][0]
        item['activity']=x['target']!=y['target']
        item['source_equal']=all(x[k]==y[k] for k in ('source_event','recent','old','event','slot'))
        item['clean']=changed and item['source_equal'] and item['activity'] and same['distinct']>=2 and all(
            same[k] for k in ('prefix','complete_prior','clock','fingers','left','left_fingers','tempo',
                              'before','omit','registration','bass','seed'))
    if not locked and changed and not same['tempo']:
        # Laboratory-only control at the same point as r024.arrival24.retained.
        # Never accept an arbitrary external clock through the reader interface.
        import play
        perform=play.perform
        def same_clock(*args,**kw):
            periods=[s['mpb'] for s in baseline['trajectory']]
            return perform(*args,**dict(kw,clock33=periods))
        with patch.object(play,'perform',same_clock):
            item['locked_control']=pair(cfg,event,lag,baseline,possible,True)
    return item


def main():
    import reader
    OUT.mkdir(exist_ok=True,parents=True)
    data=[]
    results={}
    found=[]
    for case in ('steps','long'):
        counts=results[case]=Counter()
        stable=False
        for seed in range(25121,25153):
            cfg=config(case,seed)
            row=dict(case=case,seed=seed,trials=[])
            data.append(row)
            counts['requested']+=1
            p,row['baseline']=trial(cfg,None)
            with hook():
                q,row['trace']=trial(cfg,dict(trace=True))
                assert bool(p)==bool(q)
                if not p:
                    counts['refused']+=1
                    continue
                assert reader.verified24(p)==reader.verified24(q) and p['fingering']==q['fingering']
                counts['completed']+=1
                for event,lag,possible in gates(q):
                    counts[f'eligible_{lag}']+=1
                    if not possible and stable:
                        continue
                    stable|=not possible
                    z=pair(cfg,event,lag,p,possible)
                    row['trials'].append(z)
                    if not possible:
                        continue
                    counts[f'possible_{lag}']+=1
                    if z.get('changed'):
                        counts[f'changed_{lag}']+=1
                    if z.get('activity'):
                        counts[f'activity_{lag}']+=1
                    if 'refused' in z['visible']:
                        counts[f'refused_{lag}']+=1
                    for test in (z,z.get('locked_control',{})):
                        if test.get('clean'):
                            counts[f'clean_{lag}']+=1
                            found.append(dict(case=case,seed=seed,event=event,lag=lag,locked=test['locked']))
                    print(case,seed,event,lag,z.get('changed'),z.get('activity'),z.get('clean'),flush=True)
            (OUT/'panel.json').write_text(json.dumps(data,indent=1)+'\n')
        print(case,counts,flush=True)
    report=dict(parent=PIN,prompts={k:config(k,25121) for k in results},counts=results,
                seeds=[25121,25152],clean=found,
                attempts=[{k:r[k] for k in ('case','seed','trials')} for r in data if r['trials']],
                declined=[r for r in data if 'refused' in r['baseline']],
                panel=sha256((OUT/'panel.json').read_bytes()).hexdigest())
    (HERE/'echo_results.json').write_text(json.dumps(report,indent=1)+'\n')


if __name__=='__main__':
    boot()
    main()
