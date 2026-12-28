"""Paired native calls on three original exercises with twelve fixed starting seeds.
.venv/bin/python -IB dev/practice/answer167_check.py
"""
from collections import Counter
from contextlib import contextmanager,nullcontext
from hashlib import sha256
from pathlib import Path
from time import process_time
from unittest.mock import patch
import json
import os
import sys

for x in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS','MKL_NUM_THREADS',
          'NUMEXPR_NUM_THREADS','BLIS_NUM_THREADS'):
    os.environ[x]='1'
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import answer167
import portable_check as port

PIN='d1a9a0eaa674f01e0901f7d091ae92ef658a282429af395d94f7cd4fafbf7f41'
OUT=port.ROOT/'local/instrument_practice/answer167'
SEEDS=tuple(range(74110,74122))
ORDER=list('ABACA')

# New bass exercises. All three letters in the gavotte begin half a bar early.
CASES={
 'gavotte':('C','2/2',90,.5,
  'G2*2 | C3*2 E3:6*2 | F3*2 D3*1 F3:6*1 | G3*2 E3:6*2 | A2*2 D3*2 | B2:6*2 C3*2 | F2*2 A2:6*2 | D3*2 G2*2 | C3*2',
  'E3:6*2 | A2*2 C3:6*2 | F2*2 G2*2 | A2*1 B2:6*1 C3*2 | G2*2',
  'C3*2 | F2*2 A2:6*2 | D3*2 F3:6*2 | E3:6*2 D3*2 | G2*2'),
 'air':('G',4,64,.75,
  'G2*2 D3*1 F#3:6*1 | E3*2 C3*2 | A2*2 C3:6*2 | D3*4 | B2:6*2 E3*2 | C3*2 A2*2 | D3*2 D2*2 | G2*4',
  'B2:6*1 C3*1 D3*2 | G2*2 B2:6*2 | A2*2 C3:6*2 | D3*4',
  'E3*2 G3:6*2 | F#3:6*2 D3*2 | E3*1 D3*1 C3*2 | D3*4'),
 'menuet':('Dm',3,90,.75,
  'D3*2 F3:6*1 | G3*2 E3:6*1 | F3*2 D3*1 | A2:#*3 | Bb2*2 G2*1 | D3*2 F3:6*1 | G3*1 E3:6*1 A2:#*1 | D3*3',
  'F3*2 A3:6*1 | G3*2 Bb2*1 | C3*2 E3:6*1 | F3*3',
  'Bb2*2 C3*1 | F2*2 A2:6*1 | G2*2 E3:6*1 | A2:#*3'),
}


def case(name,seed):
    key,meter,bpm,level,*sections=CASES[name]
    route=[sections[ord(c)-65] for c in ORDER]
    text=(' ' if name=='gavotte' else ' | ').join(route)
    return dict(text=text,key=key,meter=meter,style=name,school='couperin',passes=1,seed=seed,
        instrument='harpsichord',timing='auto',closing='key',bpm=bpm,tries=1,florid=level,
        form=dict(kind='rondeau',order=ORDER,counts=[len(s.replace('|',' ').split()) for s in route]))


def setup():
    player,_,raw,meta=port.build('167')
    assert meta['checkpoint']==PIN
    api={}
    sys.path.insert(0,str(player))
    os.chdir(player)
    exec(compile(raw['bridge.py'],'bridge.py','exec'),api)
    assert Path(api['reader'].__file__).parent==player
    return api,meta


def hand(body):
    start=body['starts'][-1]
    phys=body['physical']
    rows=[(r['tick']-start,r['pitch'],r['end']-start,r['track'],r.get('finger')) for r in phys['rows']
          if start<=r['tick']<phys['cut']]
    return sorted(rows)


@contextmanager
def count_original(stats):
    from r121 import phrase121
    from r167 import named167
    from r122 import speak122
    from r126 import touch126
    old_select=phrase121.alternative
    old_contacts=named167.contacts
    old_touch=touch126.play
    old_before=speak122.before
    def select(p,i,cands,idx,draw):
        stats['lineChoices']+=1
        if len(cands)<2: stats['single']+=1
        elif not phrase121.worth(p,i): stats['protectedLine']+=1
        elif len(cands[idx]['keys'])<4: stats['shortLine']+=1
        elif cands[idx].get('twice') or cands[idx].get('revive'):stats['existingTransformation']+=1
        else:stats['longLine']+=1
        val=old_select(p,i,cands,idx,draw)
        if val!=idx:stats['alternate']+=1
        return val
    def keys(*args):
        stats['detailRequests']+=1
        result=old_contacts(*args)
        if len(result)>=3:stats['threeKeys']+=1
        return result
    def touch(*args):
        stats['retakeCalls']+=1
        groups,visited=old_touch(*args)
        if visited:stats['retakeResponses']+=1
        return groups,visited
    def before(p,i,events):
        stats['visits']+=1
        if p.env.sl[i].d==2:
            stats['twoBeat']+=1
            if getattr(p,'window122',None) is not None:stats['twoBeatReserved']+=1
        return old_before(p,i,events)
    with patch.object(phrase121,'alternative',select),patch.object(named167,'contacts',keys),\
         patch.object(touch126,'play',touch),patch.object(speak122,'before',before):
        yield


def exercise(api,cfg,active):
    old=api['_read']
    reads=[]
    log=[]
    stats=Counter()
    def read(part,section=False):
        instrument=count_original(stats) if not active and len(reads)==4 else nullcontext()
        with instrument:
            raw=old(part,section=section)
        reads.append((part,json.loads(raw)))
        return raw
    from r122 import speak122
    before=speak122.before
    with patch.dict(api,_read=read),answer167.policy(cfg,log) if active else nullcontext():
        result=json.loads(api['realize'](json.dumps(cfg)))
    assert speak122.before is before
    if 'error' in result:return dict(error=result['error'],log=log)
    assert len(reads)==5
    assert result['sha256']==api['fingerprint']([result[k] for k in ('notes','bass','length')])
    assert [s['previous'] for s in result['trace']['sections']]==[0,0,1,0,2]
    last,r=reads[-1]
    incoming=last['continuation']['after']
    body=api['state_of'](incoming)
    assert body['physical']==reads[-2][1]['join29']['after']['body']['physical']
    a2=reads[2][1]['join29']['after']['body']
    record=body['strains']['recall']['A']
    assert record['keys']==[[a,m] for a,m,b,t,f in hand(a2) if t==2]
    for item in log:
        if 'prior' in item:
            assert item['prior']==[(a-item['start'],m)for a,m in record['keys'] if item['start']<=a<item['stop']]
    out=r['join29']['after']['body']
    assert out['closed'] and r['join29']['before']==incoming['digest']
    assert r['seed']==last['seed'] and cfg['tries']==1
    return dict(schedule=result['sha256'],prior=incoming['digest'],firstFour=[q['sha256'] for _,q in reads[:-1]],
        a2=record['keys'],a3=hand(out),seed=r['seed'],clock=api['fingerprint']([result['bass'],result['length'],
        out['physical']['tempo'],r['join29']['pause_ms']]),log=log,original=dict(stats),contacts=r['notes'])


def compare(old,new):
    if 'error' in old or 'error' in new:
        return dict(result='refused',control=old.get('error'),trial=new.get('error'))
    assert all(old[k]==new[k] for k in ('firstFour','prior','a2','seed'))
    if old['schedule']==new['schedule']:return dict(result='same')
    # Independent proof of locality by comparing the two physical witnesses,
    # with no edits to either performance. Ignore changes to finger assignment.
    def right(q):return {(a,m):u for a,m,u,t,_ in q['a3'] if t==2}
    def left(q):return [row[:4] for row in q['a3'] if row[3]!=2]
    x,y=right(old),right(new)
    added=sorted(y.keys()-x.keys())
    changed=sorted((a,m,x[a,m],y[a,m]) for a,m in x.keys()&y.keys() if x[a,m]!=y[a,m])
    timing=old['clock']==new['clock']
    bass=left(old)==left(new)
    proposals=[q for q in new['log'] if q['status']=='proposed' and sorted(q['contacts'])==added]
    split=any(all(any(m==k and start<end<on and y[on,k]==stop and (end,k) in q['lifts']
        for start,m,stop,end in changed) for on,k in added) for q in proposals)
    matched=timing and bass and split and 0<len(added)==len(changed)<=2 and not x.keys()-y.keys()
    return dict(result='isolated' if matched else 'spill',clock=timing,left=bass,added=added,changed=changed,
                removed=sorted(x.keys()-y.keys()))


def save(path,data):
    with (OUT/path).open('x') as f:json.dump(data,f,indent=1,allow_nan=False)


def main():
    assert __debug__
    api,meta=setup()
    OUT.mkdir(exist_ok=True,parents=True)
    save('plan.json',dict(meta=meta,seeds=SEEDS,cases=CASES,scriptHashes={s.name:sha256(s.read_bytes()).hexdigest()
        for s in HERE.glob('answer167*.py')}))
    start=process_time()
    rows=[]
    counts=Counter()
    original=Counter()
    for name in CASES:
        for seed in SEEDS:
            cfg=case(name,seed)
            control=exercise(api,cfg,False)
            trial=exercise(api,cfg,True)
            comparison=compare(control,trial)
            refused=Counter(q['status'] for q in trial['log'])
            original.update(control.get('original',{}))
            counts.update(refused)
            rows.append(dict(name=name,seed=seed,**comparison))
            save(f'{name}-{seed}.json',dict(config=cfg,control=control,trial=trial,comparison=comparison))
            print(name,seed,round(process_time()-start,1),comparison['result'],dict(refused),comparison.get('trial'),flush=True)
    save('summary.json',dict(rows=rows,original=dict(original),opportunities=dict(counts)))
    print(Counter(r['result'] for r in rows),counts,original,flush=True)


if __name__=='__main__':
    main()
