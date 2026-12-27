"""Try one previously withdrawn entry without changing a single earlier finger."""
from collections import Counter
from contextlib import nullcontext
from hashlib import sha256
import json,os,sys
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from overlap import FROZEN,refs,longest,ROOT,ARMS
player=ROOT/ARMS['reserved']
meta=json.loads((player/'r028/manifest.json').read_bytes())
assert all(sha256((player/k).read_bytes()).hexdigest()==v for k,v in meta['files'].items())
os.chdir(player)
sys.path.insert(0,str(player))
import reader,legacy06,voice14,keyaudit,substitution15
from r028 import ground28 as g

def overlaps(p,raw):
    rows=[]
    notes,tempo,ppq=raw
    time=keyaudit.clock(tempo)
    for row in p['round022']['details']['approaches']:
        assert not row['faults']
        i=row['slot']
        a,b=p['structure'][i:i+2]
        t,u=row['start'],row['join']
        v=round(ppq*(b['t']+b['d']))
        key,=set(a['voicing'])&set(b['voicing'])
        k,=[(x,y,m) for x,y,m,h in notes if h==2 and x<u<y and key==m]
        rows.append([longest(notes,x,y,s['voicing'],s['b'],k,time)/(ppq*1000)
                     for x,y,s in [(t,u,a),(u,v,b)]])
    return rows


def entry(p,i):
    return [n for n in p['actions'] if n['i']==i and n['hand']=='R']


def experiment(before,packet,respond,row):
    ref=native(before,packet,respond)
    cfg=packet['config']
    audit=ref['round022'].get('ground28',{})
    if not audit.get('suppressed'):
        return ref
    suppressed=set(audit['suppressed'])
    i=min(suppressed)
    start=round(ref['structure'][i]['t']*960)
    assert i not in cfg['rh_options']['omit'] and i in audit['held']
    assert not any(n['kind']=='practice' for n in entry(ref,i))
    written=g.written(before,{})
    targets={k:written[k] for k in audit['held']}
    muted=sorted(set(cfg['rh_options']['omit'])|(suppressed-{i}))
    request=dict(cfg['round022'],landings={r['event']:r['degree'] for r in written.values()})
    job=dict(packet,config=dict(cfg,round022=request,rh_options=dict(cfg['rh_options'],omit=muted)))
    row['outside_before']=any(n['m']%12 not in before['structure'][i]['pcs'] for n in entry(before,i))
    initial=keyaudit.decode(legacy06.encode(ref))
    old=overlaps(ref,initial)
    row.update(slot=i,prior=[n['m'] for n in entry(ref,i)],overlap=old)
    for mode in ('unrestricted','space'):
        detail=row[mode]=dict(accepted=False,opportunities=0)
        natural=voice14.Player.arrange
        def small(self,j,*args,**kw):
            if j!=i:
                return natural(self,j,*args,**kw)
            # The existing forced fork changes entry and exit, leaving the choice
            # among physically available voices in the native learned sampler.
            with patch.object(self,'forced',dict(self.forced)|{i:'space'}):
                answer=natural(self,j,*args,**kw)
                detail['opportunities']+=int(self.log[-1].get('fork',{}).get('chosen')=='space')
                return answer
        try:
            with g.schedule(before,targets), (patch.object(voice14.Player,'arrange',small)
                                              if mode=='space' else nullcontext()):
                trial=g.handle(job,respond)
            g.prove(ref,trial,start,muted)
        except (ValueError,AssertionError,legacy06.Rejected) as err:
            why=err.args[1][0]['stage'] if err.args[:1]==('No verified reading',) else str(err)
            detail['refused']=why[:100] or 'Native guard'
            continue
        midi=legacy06.encode(trial)
        raw=keyaudit.decode(midi)
        assert sha256(midi).hexdigest()==trial['round022']['sha256']
        assert keyaudit.scan(*raw)['passed'] and substitution15.verify(*raw,trial['fingering']['assignments'])
        assert not trial['counterpoint']['parallels'] and not trial['counterpoint']['unprepared']
        new=overlaps(trial,raw)
        notes=entry(trial,i)
        grip=set(trial['structure'][i]['pcs'])
        line=[n['m'] for n in notes if n['kind'] not in ('place','resolution','spread')]
        heard=any(a==c and a%12 in grip and b%12 not in grip and 1<=abs(a-b)<=2
                  for a,b,c in zip(line,line[1:],line[2:]))
        lost=[k for k,(a,b) in enumerate(zip(old,new,strict=True)) if min(a)>=80>min(b)]
        later=lambda p:[n for n in p['actions'] if n['i']>i]
        detail.update(midi=sha256(midi).hexdigest(),overlap=new,keys=[n['m'] for n in notes],
                      motion=line,kinds=sorted({n['kind'] for n in notes}),lost=lost,
                      changed_later=later(ref)!=later(trial),upper_motion=heard)
        if not heard or lost:
            detail['refused']='lost overlap' if lost else 'no new departure and return'
        else:
            detail['accepted']=True
    return ref


native=g.plan


def run():
    rows=[]
    for idx,(case,r) in enumerate(zip(FROZEN['test'],refs('test','reserved'),strict=True)):
        if not r.get('details',{}).get('ground28',{}).get('suppressed'):
            continue
        cfg=case['cfg']
        row=dict(index=idx,seed=cfg['seed'],instrument=cfg['instrument'],reference=r['midi'],degree=case['degree'])
        with patch.object(g,'plan',lambda *args:experiment(*args,row)):
            p=reader.chains(**cfg)
        assert sha256(reader.verified28(p)).hexdigest()==row['reference']
        rows.append(row)
        print(idx,*(row[k].get('refused','yes') for k in ('unrestricted','space')),flush=True)
    assert len(rows)==19
    digest=lambda p:sha256(p.read_bytes()).hexdigest()
    report=dict(checkpoint=meta['sha256'],plan=digest(HERE/'PLAN.md'),test=digest(HERE.parent/'frozen.json'),
                code=digest(Path(__file__).resolve()),rows=rows)
    for mode in ('unrestricted','space'):
        report[mode]=dict(reasons=Counter(r[mode].get('refused','retained') for r in rows),
                          passed=Counter(r['instrument'] for r in rows if r[mode]['accepted']))
        print(mode,report[mode])
    (HERE/'results.json').write_text(json.dumps(report,indent=1,default=lambda a:a.item())+'\n')

if __name__=='__main__':
    run()
