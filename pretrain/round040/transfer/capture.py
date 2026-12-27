"""Embargoed ordinary baseline. Capture each R039 performance once on the frozen R040 panel."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
from copy import deepcopy
import json
import os
import sys
import traceback

for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS','MKL_NUM_THREADS'):
    os.environ[k]='1'

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
LOCAL=ROOT/'local/round040/transfer'
PINS={
    'round039/player-4229d35dfbfe':'c62a35688a04e33beefb675fbd6d6a41ca64986f73c839c4e99ca72a4f4947e7',
}
FREEZE='c6b82a4cd65fba3b4c59e4528ae017429f5c41e2ff7425f5f479884340956c1c'


def digest(v):
    return sha256(v).hexdigest()


def encode(v):
    return json.dumps(v,sort_keys=True,allow_nan=False,default=lambda x:x.item()).encode()


def fp(v):
    return digest(encode(v))


def checked(path,wanted):
    data=path.read_bytes()
    assert digest(data)==wanted,path
    return data


def jobs():
    assert __debug__ and sys.dont_write_bytecode
    pin=json.loads(checked(HERE/'frozen.json',FREEZE))
    checked(HERE/'PLAN.md',pin['plan'])
    checked(HERE/'freeze.py',pin['method'])
    panel=json.loads(checked(HERE/'panel.json',pin['panel']))
    assert len(panel)==128
    return panel,pin


def init(name):
    player=ROOT/'local'/name
    manifest=json.loads((player/('r'+name[5:8])/'manifest.json').read_bytes())
    assert manifest['sha256']==fp(manifest['files']) and manifest['sha256'].startswith(player.name[7:])
    for path,check in manifest['files'].items():checked(player/path,check)
    sys.path.insert(0,str(player))
    os.chdir(player)
    import reader
    assert Path(reader.__file__).parent==player


BASIC=('place','spread','resolution')


def tick(s):
    return round(s['t']*960)


def arrivals(job):
    cfg=job['cfg']
    n=len(cfg['text'].replace('|',' ').split())
    return [(k+1)*n-1 for k in range(cfg['passes'])]


def phase(job,i):
    if i!=arrivals(job)[-1]:return 'return'
    return 'pre-ending' if 'finish' in job['cfg'] else 'terminal'


def inspect(job,p):
    """R035 rank, tie, third and coverage proof on every written position, including the last."""
    if p['status']!='played':
        return dict(status=p['status'],complete=False,reason=p.get('reason',p.get('error')),joins=[])
    key=job['cfg']['key']
    root={'Cm':7,'Dm':9,'Am':4,'Gm':2}[key]
    third=4 if job['degree']=='V' else 3
    steps={0:0,5:third-5,10:-3}
    ns=p['notes']
    assert len(p['structure'])==arrivals(job)[-1]+1+int('finish' in job['cfg'])
    assert p['score']['seed']==job['cfg']['seed'] and p['score']['key']==key
    assert p['fingers']==fp(p['assignments'])
    rows=[]
    for i in arrivals(job):
        a,b=p['structure'][i-1:i+1]
        start,join,stop=tick(a),tick(b),round(960*(b['t']+b['d']))
        assert a['b']==b['b']+1 and b['b']%12==root
        assert a['degrees']=={'7':root,'6':(root+10)%12,'3':(root+5)%12}
        assert b['degrees']=={'8':root,'5':(root+7)%12,'3':(root+third)%12}
        src,dst=a['voicing'],b['voicing']
        assert len(src)==len(dst)==3 and src==sorted(src) and dst==sorted(dst)
        target=[m+steps[(m-root)%12] for m in src]
        fixed,=[m for m in src if m%12==root]
        def grip(t):
            return {m for x,y,m,h in ns if h==2 and x<=t<y}
        def cover(m,l,r):
            return 5*sum(max(0,min(y,r)-max(x,l)) for x,y,k,h in ns if k==m and h==2)>=r-l
        early=start+(join-start)//5
        probe=join+(stop-join)//5
        sounding=grip(probe)
        pcs={(m-root)%12 for m in sounding}
        reach=[(x,y) for x,y,m,h in ns if h==2 and m==fixed]
        issues=[]
        if not all(any(x==t and m==key and h==0 for x,y,m,h in ns)
                   for t,key in ((start,a['b']),(join,b['b']))):issues.append('bass')
        if dst!=target:issues.append('ranks')
        if not any(x<join<y for x,y in reach):issues.append('tie')
        if third not in pcs or 7-third in pcs:issues.append('third')
        if any(not cover(m,start,join) or not cover(k,join,stop)
               for m,k in zip(src,target,strict=True) if m!=fixed):issues.append('coverage')
        if any(x<start and probe<y for x,y in reach):mode='earlier_through_probe'
        elif any(x<start and join<y for x,y in reach):mode='earlier_short'
        elif any(x<join<y for x,y in reach):mode='from_seventh'
        elif any(x<join<y and m%12==root and h==2 for x,y,m,h in ns):mode='other_octave'
        elif any(join<=x<=probe for x,y in reach):mode='renewed'
        else:mode='released'
        before=activity(p['initial']['actions'],i)
        after=activity(p['actions'],i)
        reserved=i-1 in p['ground'].get('held',[])
        faulty=any(v['slot']==i-1 for v in p['ground'].get('faults',[]))
        rows.append(dict(slot=i,kind=phase(job,i),issues=issues,mode=mode,reserved=reserved,
                         faulty=faulty,marked=bool(reserved and faulty and before),
                         lost=bool(reserved and faulty and before and not after),before=before,after=after,
                         extendable=any(x<start and early<y<=join for x,y in reach),
                         approach_probe=set(src)<=grip(early),target_probe=set(target)<=sounding,
                         held=fixed,prior=start,join=join,probe=probe))
    return dict(status='played',midi=p['midi'],fingers=p['fingers'],joins=rows,
                complete=all(not v['issues'] for v in rows),native=p['complete'],
                active=sum(n['hand']=='R' and n['kind'] not in BASIC for n in p['actions']),
                right=sum(h==2 for x,y,m,h in ns),omit=p['omit'])


def activity(actions,i):
    return sorted((round(n['on']*960),round(n['end']*960),n['m'],n['kind']) for n in actions
                  if n['hand']=='R' and n['i']==i and n['kind'] not in BASIC)


def measure(item):
    import reader,keyaudit,substitution15,mr09
    from r024.physical.physical24 import analyze
    from r029 import join29
    from r028 import ground28
    from instrument import render
    initial={}
    plan=ground28.plan
    def observe(base,*args,**kwargs):
        # Copy the actually proposed performance on entry. No score, solver or offer edits.
        assert not initial
        initial.update(actions=deepcopy(base['actions']),structure=deepcopy(base['structure']),
                       registration=deepcopy(base['registration']),midi=base['round022']['sha256'])
        return plan(base,*args,**kwargs)
    try:
        with patch.object(ground28,'plan',observe):
            p=reader.chains(**item['cfg'])
    except reader.NoReading as exc:
        return dict(status='declined',reason=str(exc))
    tr=p['round024']
    assert tr['model']=='R039' and tr['seed']==item['cfg']['seed']
    assert tr['instrument']==p['instrument']==item['cfg']['instrument'] and tr['school']==item['cfg']['school']
    assert initial['midi']==tr['ground28']['source']
    assert initial['registration']==p['registration']
    midi=reader.verified24(p)
    raw=keyaudit.decode(midi)
    notes,tempo,ppq=raw
    rows=p['fingering']['assignments']
    assert ppq==960 and digest(midi)==tr['sha256']
    assert keyaudit.scan(*raw)['passed'] and substitution15.verify(*raw,rows)
    assert mr09.verify(p,raw)==p['mr09']['joined']
    assert notes==sorted((round(n['on']*ppq),round(n['end']*ppq),n['m'],
                         0 if n['bass'] else 1 if n['hand']=='L' else 2) for n in p['actions'])
    assert notes==sorted((n['tick'],n['end'],n['pitch'],n['track']) for n in rows)
    summary=analyze(p,raw)['summary']
    try:
        join29.complete(p,join29.sevenths(p,None),rows)
        complete=True
    except (ValueError,AssertionError) as exc:complete=str(exc)
    assert reader.verified24(p)==midi
    return dict(status='played',initial=initial,model=tr['model'],
                registration=fp(p['registration']),tuning_exact=p['temperament']==render.tuning(n['m'] for n in p['actions']),
                keyboard=True,assigned=True,ledger=True,midi=digest(midi),fingers=fp(rows),assignments=rows,
                clock=tempo,notes=notes,actions=p['actions'],structure=p['structure'],
                score={k:p[k] for k in ('bass','seed','key','registration','expanded','meter','instrument')},
                ground=tr.get('ground28',{}),details=tr['details']['approaches'],omit=tr['omit'],
                complete=complete,unresolved=summary['unresolved_exact'],
                parallels=p['counterpoint']['parallels'],unprepared=p['counterpoint']['unprepared'])


def trial(payload):
    index,item=payload
    try:
        r=json.loads(encode(measure(item)))
        return dict(index=index,audit=inspect(item,r),**r)
    except Exception:return dict(index=index,status='error',error=traceback.format_exc())


def main():
    panel,manifest=jobs()
    LOCAL.mkdir(parents=True,exist_ok=True)
    for name,check in PINS.items():
        checked((ROOT/'local'/name).with_suffix('.zip'),check)
        rows=[]
        with ProcessPoolExecutor(max_workers=2,initializer=init,initargs=(name,)) as pool:
            for i,r in enumerate(pool.map(trial,enumerate(panel))):
                assert r['index']==i
                if 'error' in r and not any('error' in row for row in rows):print(r['error'],flush=True)
                rows.append(r)
                if (i+1)%16==0:print(name,'finished',i+1,'errors',sum('error' in v for v in rows),flush=True)
        raw=encode(dict(archive=check,panel=manifest['panel'],method=digest(Path(__file__).read_bytes()),results=rows))
        path=LOCAL/(name.split('/')[-1]+'.json')
        if path.exists():assert path.read_bytes()==raw
        else:path.write_bytes(raw)
        print(name,digest(raw),flush=True)
        assert all('error' not in v for v in rows)


if __name__=='__main__':main()
