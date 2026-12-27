"""Rebuild counts, audit provenance and run additional family and contamination controls."""
from collections import Counter,defaultdict
from dataclasses import replace
from math import log
from statistics import mean
import json
import re
import subprocess,sys
import extract,fit,law26
import scores as s


def controls():
    unit=s.PPQ
    def line(seq,step=1):
        return [s.Key(0,1,k*step*unit//2,(k+1)*step*unit//2,m,k*step*unit//2,
                      4*unit,unit) for k,m in enumerate(seq)]
    def points(ns):
        return list(extract.opportunities(ns,Counter(),Counter()))
    def paths(ns):
        return [r for r in points(ns) if r[0]=='path']
    # Only interior taps, not a sign, tie, chord, disconnected voice or crossed ending.
    a=line([60,62,60])
    row,=paths(a)
    assert row[4]==unit and row[8:12]==[1,'alternation',0,'down']
    assert not paths([a[0],replace(a[1],marks=('mordent',)),a[2]])
    assert not paths([a[0],replace(a[1],v=2),a[2]])
    assert not paths([a[0],replace(a[1],part=1),a[2]])
    assert not paths([a[0],replace(a[1],reject='tie'),a[2]])
    assert not paths([a[0],replace(a[1],reject='chord'),a[2]])
    assert not paths([a[0],a[2]])
    assert paths(line([60,60],2))[0][8:12]==[0,'direct',None,None]
    grace=replace(a[0],before=(62,))
    assert points([grace])[0][12]=='down'
    assert extract.ink(replace(grace,marks=('ornamentTrill',)))=='other'
    assert extract.ink(replace(a[0],marks=('ornamentTurn','ornamentTrill')))=='other'
    assert extract.route([60,62,64])=='run' and extract.route([60,62,61])=='reversal'
    assert extract.route([60,64,61])=='wide' and extract.route([60,60,62])=='mixed'
    # Intervals and rhythms survive global transposition and uniform rescaling.
    seq=[60+(k*k)%13 for k in range(32)]
    a,b=extract.fingerprint(line(seq)),extract.fingerprint(line([k+9 for k in seq],2))
    assert a==b and a[1]
    partial=extract.fingerprint(line(seq[:17]+[67,69,70]))
    rows=[dict(file=str(i),source='test',exposure='earlier',n=30,group=str(i),split=split)
          for i,split in enumerate(('test','train','train'))]
    extract.deduplicate(rows,{id(r):v for r,v in zip(rows,(a,b,partial),strict=True)})
    assert rows[1]['reject']=='full_match' and rows[2]['reject']=='held_overlap'
    # Isolate the prediction module, with just the standard library.
    subprocess.run([sys.executable,'-IBS','-c',"""
import sys,json
sys.path.insert(0,'.')
import law26 as law
weights=json.load(open('tables.json'))
for task in law.TASKS:
    path=task in ('move','begin','shape','join')
    ctx=dict(bar=4,pulse=1,beat=0,prev_length=1,prev=2,goal=-2,top=True)
    if not path:
        ctx['length']=.5
    full=law.predict(weights,task,**ctx)
    assert abs(sum(full.values())-1)<1e-10 and min(full.values())>0
    assert law.predict(weights,task,mode='past',**ctx)==law.predict(weights,task,mode='past',**dict(ctx,goal=4))
    if path:
        try:
            law.predict(weights,task,length=.5,**ctx)
        except ValueError:
            continue
        raise AssertionError('Subdivided duration admitted')
"""],cwd=s.HERE,check=True)


def family(item):
    group=item['group']
    if group.startswith(('BWV','F00','wq')):
        return 'bach'
    if re.match('K[0-9]',group):
        return 'scarlatti'
    return item['source']


def omitted(groups,block):
    heads={name:[{} for _ in range(5)] for name in law26.TASKS}
    counts=Counter()
    for group,files in sorted(groups.items()):
        if files[0]['split']!='train' or family(files[0])==block:
            continue
        for name,items in fit.examples(files).items():
            fit.accumulate(heads[name],items,len(law26.TASKS[name]))
            counts[name]+=len(items)
    return heads,counts


def main():
    controls()
    for path in s.PINS:
        s.load(path)
    results=json.loads((s.HERE/'results.json').read_bytes())
    for name,digest in results['sha256'].items():
        assert extract.sha((s.HERE/name).read_bytes())==digest
    groups=fit.split()
    models=fit.training(groups)
    assert models['full']==json.loads((s.HERE/'tables.json').read_bytes())
    blocked={b:omitted(groups,b) for b in ('bach','scarlatti')}
    counts=Counter()
    new=Counter()
    hands=defaultdict(Counter)
    held=defaultdict(lambda:defaultdict(list))
    for group,files in sorted(groups.items()):
        assert len({f['exposure'] for f in files})==1
        source=files[0]['source']
        split=files[0]['split']
        if split=='train':
            assert all(f['profile']['held']==0 for f in files)
        for file in files:
            if file.get('license'):
                assert file['license'] in ('cc-zero','publicdomain') and file['url'].endswith('/'+file['file'])
            unseen=file['exposure']=='added' and not file['past']
            if unseen:
                new['files']+=1
            for r in fit.rows(file):
                task,bar,pulse,beat,d,prior,before,goal,n,lab,early,end,grace,v,count,top=r
                assert lab in extract.CLASSES[task] and 0<=beat<bar
                assert v>0 and count>=1 and top in (0,1)
                if split=='train':
                    if unseen:
                        new[task]+=1
                        if task=='sign' and lab!='plain':
                            new['marked']+=1
                    hands[task].update({'single_layer':int(count==1),'other_layer':int(count>1),
                                        'highest':top,'lower':1-top})
                    counts[task]+=1
        if split=='train':
            continue
        block=family(files[0])
        tag=source+'/'+split
        for name,items in fit.examples(files).items():
            if block not in blocked:
                continue
            head=blocked[block][0][name]
            measure=Counter()
            for tags,y in items:
                p=law26.probabilities(head,tags)
                clock=law26.probabilities(head,tags,'clock')
                full=fit.predict(models,name,tags,'full')
                measure.update(dict(block=-log(p[y]),blocked_clock=-log(clock[y]),full=-log(full[y])))
                if name in ('mark','move','begin'):
                    measure.update(dict(observed=y,estimated=full[1]))
            held[tag][name].append({k:v/len(items) for k,v in measure.items()})
    summary={}
    for tag,tasks in held.items():
        z=summary[tag]={}
        for name,cases in tasks.items():
            stat={k:round(mean(r[k] for r in cases),7) for k in cases[0]}
            assert stat['full']==results['sets'][tag][name]['full']['loss']
            z[name]=dict(stat,n=len(cases),wins=sum(r['block']<r['blocked_clock'] for r in cases))
    # Report numerical mass independently of the number of original labels.
    values=sum(v['values'] for v in results['trained'].values())
    occupied=sum(v['nonzero'] for v in results['trained'].values())
    report=dict(reloaded=values,nonzero=occupied,portable=True,fitted_reproduced=True,
                grammar=True,extra_inherited_ledger_clear=new,
                onset_layers=hands,counts=counts,
                blocked_training_counts={k:v[1] for k,v in blocked.items()},transfer=summary)
    extract.write(s.HERE/'checks.json',report)
    print('Passed',counts,new,values,occupied)


if __name__=='__main__':
    main()
