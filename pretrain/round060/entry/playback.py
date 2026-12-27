"""R059 playback ablation. Patch only the native precommit hook, in this process."""
from pathlib import Path
from collections import Counter,defaultdict
from statistics import median
from unittest.mock import patch
from hashlib import sha256
import sys,json,os,traceback
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
D=Path(__file__).resolve().parent
ROOT=D.parents[2]
OUT=ROOT/'local/round060/entry'
OUT.mkdir(parents=True,exist_ok=True)
P=ROOT/'pretrain'
sys.path[:0]=[str(D),str(P/'round054/regression'),str(P/'round025/opening')]
import entry60,capture,panel,numpy as np
def digest(data):return sha256(data).hexdigest()
def stored(path,h):
    raw=path.read_bytes()
    assert digest(raw)==h,path
    return raw
PINS={'pretrain/round025/opening/panel.py':'11cb4b41971b2cb0d1413f0226dc605ff7c02a5978c8f58bbbb7d624a5622327',
      'pretrain/round054/regression/capture.py':'a1757b0fa6d8e7d8c2b047c90be7e78de88de4ebb47bab10bb58ce0900dbcd8b',
      'pretrain/round059/candidate.json':'7d65f5ab17599d15a6534e8f6fe0d62ed9de87be9d66cdfaa7ca37f635ef2b8a',
      'pretrain/round060/entry/PLAY.md':'e2900891afffce5783e655ea08c9400a718eb23836bf0fd4db93b8a5dc56ba46',
      'pretrain/round060/entry/entry60.json':'cbe56b8425995be09a5de6ba3c26d7b8ff2af43b48622a94e27baa21e005b51b',
      'pretrain/round060/entry/entry60.py':'fb9b0577b5a726267c1b7cb59313d7225b73d21c7060a7e045686adae13c57f2'}
for path,h in PINS.items():stored(ROOT/path,h)
seal=json.loads((P/'round059/candidate.json').read_text())
path=ROOT/'local/round059'/seal['source']
capture.check(path,'059',seal['after_sha256'])
import reader,keyaudit,figures,mr09,grips04,substitution15
from r025.opening import execute25
from r024.strokes import strokes24
from r049 import rise49
from r042 import memory42
from r029 import join29
from r044 import back44
assert reader.chains is reader.round059 and Path(reader.__file__).parent==path
ARMS=('both','dyad_hidden','score','empty')
def jobs(screen):
    for name in panel.CASES:
        for seed in range(25081,25105) if name=='long' else range(71102,71110):
            yield name+'-'+str(seed),panel.config(name,seed),None
    file=ROOT/'local/round059/regression.jsonl'
    old=list(map(json.loads,stored(file,'cba55c75f7b2a4b27c44bd57e805e8a3109ea680fd820c94b30b459e367fea19').splitlines()))
    info=json.loads(stored(P/'round059/regression.json','f11e6c8de91f5d38d6bff2306fc7dfc70d64511d79d7f95cf9737dd4cabffb3c'))
    cases=list(capture.requests())
    assert len(cases)==len(old)==len(info['jobs'])==400
    for i,((group,index,cfg,degree,match),original,check) in enumerate(zip(cases,old,info['jobs'],strict=True)):
        assert check['case']==group+'-'+str(index) and check['midi']==original['midi']
        if cfg.get('instrument','harpsichord')!='harpsichord':
            screen['organ']+=1;continue
        ev=defaultdict(list)
        for a in original['acts']:
            if a['hand']=='R':ev[a['event']].append(a)
        def candidate(j,acts):
            keys={n['m']for n in acts}
            return (len(keys)==len(acts)==3 and max(keys)-min(keys)<=12 and
                    all(a['kind']in ('place','spread')and a['through']==j for a in acts))
        if not any(candidate(j,a)for j,a in ev.items()):
            screen['no_fresh_triple']+=1;continue
        screen['run']+=1
        yield 'reg'+str(i),cfg,original['midi']

def verified(p):
    raw=reader.verified59(p)
    doc=reader.performance(p)
    assert doc['midi']==digest(raw)==p['round024']['sha256']
    notes,tempo,ppq=data=keyaudit.decode(raw)
    fingers=p['fingering']['assignments']
    assert notes==sorted((r['tick'],r['end'],r['pitch'],r['track'])for r in fingers)
    assert notes==sorted((r['start'],r['stop'],r['pitch'],r['track'])for r in doc['contacts'])
    assert ppq==960 and keyaudit.scan(*data)['passed'] and substitution15.verify(*data,fingers)
    assert mr09.verify(p,data)==p['mr09']['joined']
    assert not doc['summary']['physical']['unresolved_exact']
    if 'strokes24' in p:assert strokes24.verify(p)==raw
    join29.complete(p,join29.sevenths(p,None),fingers)
    assert all(back44.physical(p,m)for m in back44.motions(p))
    return data

def previous(p,data):
    notes,tempo,ppq=data
    clock=keyaudit.clock(tempo)
    history=[];periods=[]
    for bass,t,d,*_ in p['bass']:
        a=round(t*ppq);z=round((t+d)*ppq)
        sec=lambda b:(clock(b)-clock(a))/(1e6*ppq)
        yield tuple(history),median(periods[-6:])if periods else .7
        contacts=[(m,sec(start),sec(min(end,z)))for start,end,m,h in notes if h!=0 and a<end and start<z]
        history.append(entry60.observe(bass,sec(z),contacts))
        periods.append(sec(z)/d)

def inspect(p,data):
    notes,tempo,ppq=data
    clock=keyaudit.clock(tempo)
    past=list(previous(p,data))
    tonic=figures.keyinfo(p['key'])[1]
    denominator=(p.get('time_signature') or [0,4])[1]
    blocked=memory42.protected(p)
    for i,s in enumerate(p['structure']):
        j=s['event']
        if j in blocked or i+2>=len(p['structure']):continue
        try:strokes24._group(p,i,'rise')
        except strokes24.Decline:continue
        a=round(s['t']*ppq)
        z=round((s['t']+s['d'])*ppq)
        sec=lambda t:(clock(t)-clock(a))/(1e6*ppq)
        if sec(z)<.45:continue
        contacts=[(m,sec(start),sec(end))for start,end,m,h in notes if h==2 and a<=start<z]
        actual=execute25.observed(s['b'],sec(z),contacts)
        if not actual or actual[0]not in ('compact','up'):continue
        h,period=past[j]
        args=(sorted(s['voicing']),s['b'],s['d'],period,s['beat']==0,(s['beat']*denominator/4)%1==0,
            s['text'] not in ('','_',None),tonic,p['bass'][j-1][0]if j else None)
        omit=[v if v[0]!=2 else (0,0,0,0.,v[4])for v in h]
        scores=dict(both=entry60.predict(*args,h),dyad_hidden=entry60.predict(*args,omit),
            score=entry60.probability(SCORE,entry60.features(*args,h,'score')),
            empty=entry60.predict(*args,[]))
        u=float(np.random.default_rng([p['seed'],j,25051]).random())
        requested={k:('up' if prob>u else 'compact') for k,prob in scores.items()}
        yield dict(i=i,j=j,actual=actual[0],width=round(1000*actual[1],4),keys=args[0],initial=round(1000*min(t for m,t,b in contacts),4),
            draw=u,prob=scores,requested=requested,dyads=sum(v[0]==2 for v in h),triple=sum(v[0]==3 for v in h),
            held=sum(v[4]for v in h),earlier=j,slot_tick=a,end=z)

def try_host(cfg,site):
    before=execute25.respond
    attempts=Counter()
    target=site['j']
    want='up'if site['actual']=='compact'else 'compact'
    def hook(player,i,events,quiet):
        assert execute25._active.get() is None
        s=player.env.sl[i]
        if s.event!=target or i!=site['i']:return before(player,i,events,quiet)
        # Call the existing R025 opening eligibility routine on the same proposed contacts.
        with execute25.policy(dict(mode='trace')):
            observed=before(player,i,events,quiet)
        assert observed is events
        log=player.log[-1].pop('opening25',None)
        if log is None:
            attempts['ineligible']+=1;return events
        right=sorted((m,a,u,h,k,v)for a,u,m,h,k,v in events if h=='R')
        if [r[0]for r in right]!=site['keys'] or log['current']!=site['actual']:
            attempts['replanned']+=1;return events
        kb=player.kb
        start=min(row[1]for row in right)
        if want=='up':
            timing=rise49.choose('rise',cfg['seed'],target)
            t=timing['width'];ratio=timing['ratio']
            ticks=[start,start+kb.ticks(t*ratio),start+kb.ticks(t)]
        else:ticks=[start]*3
        if kb.sec(ticks[-1]-player.a)>.24 or kb.sec(min(n[2]for n in right)-ticks[-1])<.055:
            attempts['time']+=1;return events
        candidate=[n for n in events if n[3]!='R']
        candidate.extend((a,u,m,h,'spread' if want=='up' else 'place',v)
                         for a,(m,_,u,h,k,v) in zip(ticks,right,strict=True))
        if not grips04.feasible(player,i,candidate):
            attempts['hand']+=1;return events
        attempts['offer']+=1
        return candidate
    try:
        with patch.object(execute25,'respond',hook):
            try:q=reader.chains(**cfg)
            except reader.NoReading:return None,dict(attempts)
    finally:assert execute25.respond is before and execute25._active.get() is None
    return q,dict(attempts)

def compare(p,base,q,heard,site):
    j=site['j'];a=site['slot_tick'];z=site['end']
    old=site['actual'];wanted='up'if old=='compact'else 'compact'
    def shape(t):
        f=t['fingering']['assignments']
        def bucket(x):
            if x['tick']<a:return 'prior'
            if x['tick']>=z:return 'later'
            return 'inside'
        groups={k:[] for k in ('prior','later','inside','left','content','ranks','onsets')}
        for n in f:
            if n['track']!=2:
                groups['left'].append(n);continue
            b=bucket(n)
            groups[b].append(n)
            if b=='inside':
                groups['content'].append((n['pitch'],n['end']))
                groups['ranks'].append(dict(n,tick=0))
                groups['onsets'].append(n['tick'])
        return {k:sorted(capture.jsonbytes(n)for n in v) for k,v in groups.items() if k!='onsets'},min(groups['onsets'],default=None)
    u,t1=shape(p);v,t2=shape(q)
    checks={k:u[k]==v[k]for k in ('prior','later','left','content','ranks')}
    checks.update(clock=base[1]==heard[1],grip=p['structure']==q['structure'],earliest=t1==t2,
        bass=p['bass']==q['bass'],marks=back44.motions(p)==back44.motions(q),
        held=set(join29.sevenths(p,None))==set(join29.sevenths(q,None)),
        changed=u['inside']!=v['inside'],memory=memory42.observations(p,base)==memory42.observations(q,heard))
    same=next((c for c in inspect(q,heard) if c['j']==j),None)
    checks['hearing']=bool(same and same['actual']==wanted)
    checks['probability']=bool(same and same['prob']==site['prob'] and same['draw']==site['draw'])
    if same and checks['hearing']:
        if wanted=='up':
            law=rise49.choose('rise',p['seed'],j)
            time=keyaudit.clock(heard[1])
            ts=sorted(time(n['tick'])/960000 for n in q['fingering']['assignments']if n['track']==2 and a<=n['tick']<z)
            checks['gap']=abs(ts[2]-ts[0]-1000*law['width'])<=1. and abs(ts[1]-ts[0]-1000*law['width']*law['ratio'])<=1.
        else:checks['gap']=same['width']==0.
    return dict(issues=[k for k,v in checks.items()if not v],result=q['round024']['sha256'],
                new_width=same['width']if same else None,new=same['actual'] if same else None)

def probe(name,cfg,expected):
    record=dict(name=name,seed=cfg.get('seed',19),sites=[])
    try:p=reader.chains(**cfg)
    except reader.NoReading as err:
        assert not expected
        record['unavailable']=str(err)[:130]
        return record
    data=verified(p)
    base=record['base']=p['round024']['sha256']
    if expected:assert base==expected
    for s in inspect(p,data):
        wanted=[k for k in ARMS if s['requested'][k]!=s['actual']]
        s.update(changes=wanted,status='unchanged')
        record['sites'].append(s)
        if not wanted:continue
        q,counts=try_host(cfg,s)
        s['attempts']=counts
        if q is None:s['status']='rejected';continue
        final=verified(q)
        if base==q['round024']['sha256']:
            assert p['fingering']==q['fingering']
            s['status']='unchanged_trial'
            continue
        diff=compare(p,data,q,final,s)
        s.update(diff,status='accepted' if not diff['issues'] and counts.get('offer') else 'outside')
    return record

def summarize(cases):
    all_sites=[(k['name'],t)for k in cases for t in k['sites']]
    out=dict(jobs=len(cases),available=sum('base'in k for k in cases),with_host=sum(bool(k['sites'])for k in cases),hosts=len(all_sites),
      directions=Counter(s['actual']for n,s in all_sites),with_dyad=sum(s['dyads']>0 for n,s in all_sites),
      with_triple=sum(s['triple']>0 for n,s in all_sites),with_prior=sum(s['j']>0 for n,s in all_sites),
      with_held=sum(s['held']>0 for n,s in all_sites),status=Counter(s['status']for n,s in all_sites),
      issues=Counter(k for n,s in all_sites for k in s.get('issues',[])),arms={})
    for arm in ARMS:
        changes=[(n,t)for n,t in all_sites if arm in t['changes']]
        safe=[(n,t)for n,t in changes if t['status']=='accepted']
        out['arms'][arm]=dict(requests=len(changes),accepted=len(safe),readings=len({n for n,t in safe}),
            to=Counter(s['new']for n,s in safe),with_prior=sum(s['j']>0 for n,s in safe),
            prior_dyad=sum(s['dyads']>0 for n,s in safe),
            contrast=sum(s['requested'][arm]!=s['requested']['both']for n,s in all_sites),
            strict_contrast=sum(s['requested'][arm]!=s['requested']['both']and s['status']=='accepted'for n,s in all_sites))
    return out

def main():
    global SCORE
    SCORE=json.loads((OUT/'score.json').read_text())
    assert SCORE['arm']=='score'
    screen=Counter()
    panel_jobs=list(jobs(screen))
    cases=[]
    errors={}
    with (OUT/'play.jsonl').open('wb')as f:
        for idx,(name,cfg,expected)in enumerate(panel_jobs):
            try:
                row=probe(name,cfg,expected)
                cases.append(row)
                f.write(capture.jsonbytes(row)+b'\n');f.flush()
                if row['sites'] or idx%10==0:
                    print(idx,name,[(s['j'],s['actual'],s['status'],s.get('issues'),s['changes'])for s in row['sites']],flush=True)
            except Exception:
                errors[name]=traceback.format_exc()
                print('ERROR',name,errors[name][-450:],flush=True)
    out=dict(source=seal,screen=screen,errors=list(errors),ordinary=summarize(cases),
        panel25=summarize([r for r in cases if not r['name'].startswith('reg')]),
        regression=summarize([r for r in cases if r['name'].startswith('reg')]),
        details=digest((OUT/'play.jsonl').read_bytes()))
    (OUT/'errors.json').write_text(json.dumps(errors,indent=1)+'\n')
    (D/'play.json').write_text(json.dumps(out,indent=1)+'\n')
    print(out['ordinary'])
    assert not errors
if __name__=='__main__':main()
