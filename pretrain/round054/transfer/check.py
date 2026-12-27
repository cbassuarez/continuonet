"""Conditional rising probability for earlier performed grips. All inputs stay local."""
from collections import defaultdict,Counter
from hashlib import sha256
from pathlib import Path
from statistics import median
from zipfile import ZipFile
import json,os,sys,math
for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS','OMP_NUM_THREADS'):
    os.environ[k]='1'
import numpy as np

D=Path(__file__).resolve().parent
ROOT=D.parents[2]
PRE=ROOT/'pretrain'
OUT=ROOT/'local/round054/transfer'
STUDY=PRE/'round025/opening'
sys.path[:0]=[str(STUDY),str(PRE/'round048/roll')]
import touch25 as law
import learn,inventory
CELL=ROOT/'local/rhythm/micro-05/performance/cells.jsonl'
PINS={**inventory.PINS,
    str(CELL.relative_to(ROOT)):'f1c8b110225027a091f315f7f8b1d6b69f0de8f2bb3b4a79abab0c502368da03',
    'pretrain/round025/opening/touch25.py':'376613e5bd7f96eb12147468379c44e2b4d593dbdc232233417a47cd230202e7',
    'pretrain/round025/opening/touch25.json':'8dcf0aa062691186d9368a2be1942e0f5b4ca3d405d4b43870bf778f58f03b0e'}

def read(p):return json.loads(p.read_bytes())
def digest(p):return sha256(p.read_bytes()).hexdigest()
def save(p,obj):p.write_text(json.dumps(obj,sort_keys=True,indent=1,allow_nan=False)+'\n')
def compact(v):return round(float(v),7)

def records():
    for name,h in PINS.items():assert digest(ROOT/name)==h,name
    for n in ('touch25.py','touch25.json'):
        assert (STUDY/n).read_bytes()==(ROOT/'local/round053/player-6dcb41c88097/r025/opening'/n).read_bytes()
    times=defaultdict(dict)
    for item in map(json.loads,CELL.read_bytes().splitlines()):
        times[item['work'],item['player'],item['take']][item['position']]=item['seconds']/item['written']
    test=defaultdict(list)
    for r in inventory.events():
        if r['work'] in (4,5):
            tag=r['tag']
            i=r['position']
            j=i
            while i-j<16 and j-1 in times[tag]:j-=1
            periods=[times[tag][n] for n in range(max(i-6,j),i)]
            assert abs(r['pulse']-(median(periods) if periods else .7))<1e-5
            r.update(x=law.clock(r['duration'],r['pulse'],r['strong']),j=j)
            test[tag].append(r)
    # Recheck earliest co-attacks rather than use event-file order to break ties.
    with ZipFile(ROOT/'local/work/acord.zip') as z:
        for name in z.namelist():
            if not name.startswith('ACoRD') or '/Performances/' not in name or not name.endswith('.mid'):continue
            m,piece,_,k=Path(name).stem.split('_')
            tag=int(piece),m,int(k)
            if tag not in test:continue
            keys=inventory.align.load_midi(z.read(name))
            for r in test[tag]:
                grip=[keys[j] for j in r['ids']]
                t=min(a for _,a,d in grip)
                assert t==r['start'] and len(set(m for m,a,d in grip))==3
                low=next(a for m,a,d in grip if m==min(r['keys']))==t
                assert low==(min(r['keys'])==r['keys'][0])
                last=min(a+d for _,a,d in grip)
                width=law.fitted()['width']
                proxy=r['first']+width<=.24 and last-t>=width+.055
                r.update(tie=sum(a==t for m,a,d in grip)>1,low=low,proxy=proxy)
    assert len(test)==70 and sum(map(len,test.values()))==2271
    return test,times

def free(r):
    return not r['early'] and not r['held'] and r['kind'] in ('compact','up')

def folds(people):
    train=[r for r in learn.read()[0] if r['work']<=3]
    assert len(train)==3435
    fitted=learn.fit(train)
    for k,v in law.fitted().items():
        if k in ('long','recent','clock','last'):
            assert np.allclose(v,fitted[k],rtol=0,atol=1e-9)
        else:assert v==fitted[k]
    return {p:learn.fit([r for r in train if r['player']!=p]) for p in people}

def collect(test,times,fold):
    people=sorted(fold)
    assert len(people)==7
    rows=[]
    def build(a,model):
        return [law.observation(r['position'],r['kind'],r['width'],r['x'],model) for r in a]
    raw={t:build(v,law.fitted()) for t,v in test.items()}
    audible={t:build([r for r in v if not r['early']],law.fitted()) for t,v in test.items()}
    for tag,items in sorted(test.items()):
        w,m,k=tag
        other=fold[m]
        ex=build([r for r in items if not r['early']],other)
        for r in items:
            if not free(r):continue
            i,j=r['position'],r['j']
            def older(t):
                start=i
                while start>j and start-1 in times[t]:start-=1
                return [v for v in audible[t] if start<=v[0]<i-4]
            prev=[v for v in audible[tag] if j<=v[0]<i]
            new=[v for v in prev if i-4<=v[0]]
            old=older(tag)
            assert old+new==prev and all(i-16<=v[0]<i for v in prev)
            def prob(history,method='long',model=None):
                assert all(a[0]<b[0] for a,b in zip(history,history[1:]))
                assert not history or history[-1][0]<i
                return law.predict(r['x'],i,history,method,model)['up']
            alt=[prob(older((w,m,1+(k-1+d)%5))+new) for d in range(1,5)]
            foreign=[prob(older((w,people[(people.index(m)+d)%7],k))+new) for d in range(1,7)]
            exc=[v for v in ex if j<=v[0]<i]
            archive=[v for v in raw[tag] if i-16<=v[0]<i]
            admitted=[v for v in archive if v[0]>=j]
            later=[v for v in audible[tag] if i-16<=v[0]<i]
            binary=[h for h in items if free(h) and j<=h['position']<i-4]
            p=dict(clock=prob([], 'clock'),recent=prob(new,'recent'),hidden=prob(new),
                   long=prob(prev),swap=alt[0],foreign=foreign[0],exclude_long=prob(exc,'long',other),
                   exclude_recent=prob(exc,'recent',other),archive=prob(archive),
                   contiguous_with_early=prob(admitted),archive_without_early=prob(later),
                   archive_recent=prob(archive,'recent'),archive_hidden=prob([v for v in archive if i-4<=v[0]]))
            assert all(0<v<1 for v in p.values())
            if not old:assert p['hidden']==p['long']
            assert p['recent']==prob(prev,'recent')
            # Slots at the same earlier positions in the same take, dropping one lag only.
            for lag in (8,16):
                p['drop'+str(lag)]=prob([v for v in prev if v[0]!=i-lag])
            long_enough=r['available']>=.45
            eligible=bool(old) and long_enough and r['low']
            if r['kind']=='up':assert r['low']
            rows.append(dict(tag=tag,position=i,y=int(r['kind']=='up'),p=p,alt=alt,foreign=foreign,
                anticipated=len(admitted)-len(prev),across_gap=len(archive)-len(admitted),
                old=len(old),recent=len(new),low=r['low'],tie=r['tie'],lag=[i-v[0] for v in old],
                eligible=eligible,duration=bool(old) and long_enough,mechanical=eligible and r['proxy'],
                parent=bool(binary) and long_enough and r['low']))
    return rows

def arrays(rows):
    w=learn.weights(rows)
    y=np.array([r['y'] for r in rows])
    probabilities={k:np.array([r['p'][k] for r in rows]) for k in rows[0]['p']}
    assert abs(w.sum()-1)<1e-8
    return w,y,probabilities

def loss(y,p):
    return -(y*np.log(p)+(1-y)*np.log1p(-p))

def summarize(rows,extended):
    w,y,v=arrays(rows)
    work=rows[0]['tag'][0]
    assert all(r['tag'][0]==work for r in rows)
    players=sorted({r['tag'][1] for r in rows})
    result=dict(n=len(rows),players=len(players),takes=len({r['tag'] for r in rows}),
        sites=len({r['position'] for r in rows}),up=int(y.sum()),
        up_players=len({r['tag'][1] for r in rows if r['y']}),earliest_ties=sum(r['tie'] for r in rows),
        rate=compact(w@y),metrics={})
    full={}
    for k,p in v.items():
        l=loss(y,p)
        b=(y-p)**2
        e=sum(abs(w@((np.floor(5*p)==i)*(p-y))) for i in range(5))
        full[k]=float(w@l),float(w@b)
        if extended or k in ('recent','long','hidden','swap','foreign'):
            result['metrics'][k]=dict(loss=compact(w@l),brier=compact(w@b),ece=compact(e),mean=compact(w@p))
    if not extended:return result
    # Expected loss of changing donor, rather than loss after averaging predictions.
    result['new_history_diagnostics']=dict(any_prior_early=sum(r['anticipated']>0 for r in rows),
        any_across_gap=sum(r['across_gap']>0 for r in rows))
    result['donors']={}
    for k in ('alt','foreign'):
        p=np.array([r[k] for r in rows])
        vals=w@loss(y[:,None],p)
        result['donors'][k]=dict(mean_loss=compact(vals.mean()),mean_brier=compact((w@((y[:,None]-p)**2)).mean()),
             by_rotation=list(map(compact,vals)),better=int((vals<full['long'][0]).sum()))
    result['switch']={k:compact(w@np.abs(v['long']-v[k])) for k in ('recent','hidden','swap','foreign')}
    result['gains']={}
    for rival,model in [('recent','long'),('hidden','long'),('swap','long'),('foreign','long'),
                        ('exclude_recent','exclude_long')]:
        dv=loss(y,v[rival])-loss(y,v[model])
        db=(y-v[rival])**2-(y-v[model])**2
        improvement=[]
        for person in players:
            mask=np.array([r['tag'][1]==person for r in rows])
            improvement.append(float(w[mask]@dv[mask]/w[mask].sum()))
        result['gains'][rival]=dict(loss=compact(w@dv),brier=compact(w@db),
            musicians=sum(x>0 for x in improvement),per_musician=list(map(compact,improvement)),
            omit_one_min=compact(min((sum(improvement)-n)/(len(players)-1) for n in improvement)))
    result['investigate']=all(full['long'][0]<full[r][0] and full['long'][1]<full[r][1]
        and result['gains'][r]['musicians']>len(players)/2 for r in ('recent','hidden')) and (
        full['exclude_long'][0]<full['exclude_recent'][0])
    return result

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    test,times=records()
    folds25=folds(sorted({t[1] for t in test}))
    rows=collect(test,times,folds25)
    result=dict(pins={**PINS,**{str(p.relative_to(ROOT)):digest(p) for p in
        [D/'PLAN.md',D/'check.py',STUDY/'learn.py',PRE/'round048/roll/inventory.py']}},works={})
    save(OUT/'rows.json',rows)
    for work in (4,5):
        sample=[r for r in rows if r['tag'][0]==work]
        panels=dict(all=sample,**{k:[r for r in sample if r[k]] for k in
            ['old','duration','eligible','mechanical','parent']})
        summaries={}
        for k,rs in panels.items():
            s=summarize(rs,k in ('all','eligible','parent'))
            summaries[k]=s
            print(work,k,s['n'],s['up'],{n:round(r['loss'],5) for n,r in s['metrics'].items()
                  if n in ('recent','long','hidden','swap','foreign','archive','exclude_recent','exclude_long')})
        result['works'][work]=summaries
    result['investigate']=all(result['works'][n][k]['investigate'] for k in ('all','eligible') for n in (4,5))
    save(D/'results.json',result)
    print('investigate',result['investigate'])

if __name__=='__main__': main()
