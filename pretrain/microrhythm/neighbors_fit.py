"""MR03. Reconstruct the digital editions, then fit direction without using signs as labels."""
from pathlib import Path
from hashlib import sha256
from collections import Counter,defaultdict
from statistics import mean
from zipfile import ZipFile
import importlib.util
import json
import math
import numpy as np
from neighbors import features,upper

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
WORK=ROOT/'local/work'
OUT=ROOT/'local/rhythm/micro-03'
SEED=122203


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def save(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=1,default=lambda v:v.tolist())+'\n')


def rebuild():
    src=WORK/'signs20'
    spec=importlib.util.spec_from_file_location('xml20',src/'extract.py')
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    report=json.loads((src/'summary.json').read_text())
    stats=Counter()
    parts=[]
    for name in ('clavecin','concerts'):
        file=mod.BANK/(name+'.zip')
        assert sha(file)==report['files'][name]['sha256']
        with ZipFile(file) as z:
            for q in sorted(z.namelist()):
                if q.endswith('.chords.tsv'):
                    parts.append(mod.get_movement(z,q,name,stats))
    assert stats['xml_matches']==stats['upper_table_chords']==22056
    assert sha256(json.dumps(parts,separators=(',',':')).encode()).hexdigest()==report['sha256']
    return parts


def split(group):
    if group=='clavecin':return 'keyboard'
    if group<='c10':return 'train'
    if group<='c12':return 'dev'
    return 'test'


def point(row):
    return row['keys'][0] if len(row['keys'])==1 else None


def linked(a,b):
    return (a['volta']==b['volta'] and point(a)!=None and point(b)!=None and
            abs(a['t']+a['holds'][0]-b['t'])<1e-6)


def phrase(track,rows):
    n=len(rows)
    def item(start,stop,other,role):
        a=rows[start]
        b=rows[stop]
        host=point(a)
        before=point(rows[start-1]) if start and linked(rows[start-1],a) else None
        after=point(rows[stop+1]) if stop+1<n and linked(b,rows[stop+1]) else None
        return dict(group=track['group'],name=track['name'],bar=a['mc'],voice=a['voice'],
            start=a['chord_id'],stop=b['chord_id'],split=split(track['group']),role=role,
            host=host,bass=a['bass'],before=before,after=after,aux=other,up=int(other>host),
            stable=a['bass']!=None and all(x['bass']==a['bass'] for x in rows[start:stop+1]),
            attacks=stop-start+1)
    for j,r in enumerate(rows):
        if (point(r)!=None and len(r['gkeys'])==1 and
            abs(point(r)-r['gkeys'][0]) in (1,2)):
            yield item(j,j,r['gkeys'][0],'lead')
    i=0
    def eligible(j):
        a,b,c=rows[j:j+3]
        return (linked(a,b) and linked(b,c) and point(a)==point(c)
                and abs(point(b)-point(a)) in (1,2) and
                max(a['holds'][0],b['holds'][0])<=.500001
                and not any(x['gkeys'] or x['akeys'] for x in (a,b,c)))
    while i+2<n:
        if not eligible(i):
            i+=1
            continue
        end=i+2
        # Skip even oscillations whose two ends disagree on the anchor.
        while end+1<n and eligible(end-1):
            end+=1
        if (end-i)%2==0:
            yield item(i,end,point(rows[i+1]),'return')
        i=end+1


def collect():
    for track in rebuild():
        if track['name'].startswith('08_huitieme_'):continue
        channels=defaultdict(list)
        for r in track['rows']:channels[r['voice']].append(r)
        for rows in channels.values():
            yield from phrase(track,rows)


def weights(rows,group='group'):
    counts=Counter(r[group] for r in rows)
    return np.array([len(rows)/len(counts)/counts[r[group]] for r in rows])


def matrix(rows,mode):
    return np.array([features(r['host'],r['bass'],r['before'],r['after'],mode) for r in rows])


def train(rows,mode):
    x=matrix(rows,mode)
    w=weights(rows)
    y=np.array([r['up'] for r in rows])
    v=np.zeros(x.shape[1])
    penalty=np.diag([0]+[10]*(len(v)-1))
    for _ in range(20):
        mu=1/(1+np.exp(-x@v))
        grad=x.T@(w*(y-mu))-penalty@v
        hess=x.T@((mu*(1-mu)*w)[:,None]*x)+penalty
        dv=np.linalg.solve(hess,grad)
        v+=dv
        if max(abs(dv))<1e-10:break
    assert max(abs(dv))<1e-8
    return v


def score(rows,fits,prior):
    if not rows:return dict(n=0)
    w=weights(rows)/len(rows)
    y=np.array([r['up'] for r in rows])
    preds={mode:1/(1+np.exp(-matrix(rows,mode)@v)) for mode,v in fits.items()}
    def loss(p):return -y*np.log(p)-(1-y)*np.log1p(-p)
    forecast=preds['full']
    groups=sorted({r['group'] for r in rows})
    def by_group(x):
        return {g:float(np.mean([a for a,r in zip(x,rows) if r['group']==g])) for g in groups}
    # Within collection shuffles hold composer, source collection and pitch-side
    # imbalance constant. Keep a full context together.
    rng=np.random.default_rng(SEED)
    perms=[]
    indices=[np.array([i for i,r in enumerate(rows) if r['group']==g]) for g in groups]
    for _ in range(100):
        shuffled=forecast.copy()
        for idx in indices:shuffled[idx]=forecast[rng.permutation(idx)]
        perms.append(w@loss(shuffled))
    preds.update(frequency=prior,equal=.5,old=.65)
    losses={k:float(w@loss(p)) for k,p in preds.items()}
    losses['shuffle']=float(np.mean(perms))
    return dict(n=len(rows),up=int(y.sum()),groups=len(groups),loss=losses,
                accuracy=float(w@((forecast>.5)==y)),
                accuracy_prior=float(w@((prior>.5)==y)),
                delta=by_group(loss(forecast)-loss(prior)),
                clear=bool(losses['full']<min(losses['frequency'],losses['shuffle'])))


def midi():
    data=OUT/'midi/neighbors.jsonl'
    assert sha(data)==json.loads((data.parent/'audit.json').read_text())['rows']
    for line in data.read_text().splitlines():
        r=json.loads(line)
        if r['eligible']:
            yield dict(host=r['principal'],before=r['before'],after=r['after'],
                       up=int(r['up']),bass=r['bass'],group=r['player'],work=r['work'],
                       strict=r['strict'],kind=r['kind'],position=r['position'])


def endings():
    # Last contact is the possible principal. Conditional on a closed return.
    # Use both candidates, never a threshold on the presence of the second side.
    rows=json.loads((OUT/'acoustic/results.json').read_text())['7']
    counts=defaultdict(Counter)
    for r in rows:
        if r['count']%2==0:continue
        change=r['label']=='opposite' and r['back']=='return'
        if r['count']+2*int(change)<7:continue
        if r['label']=='opposite' and not change:continue
        counts[r['player']][int(change)]+=1
    rates=[(x[1]+1)/(sum(x.values())+2) for x in counts.values()]
    return dict(eligible=sum(sum(x.values()) for x in counts.values()),
                switch=sum(x[1] for x in counts.values()),
                by_player=counts,rate=mean(rates))


def fit():
    rows=list(collect())
    table=OUT/'score.jsonl'
    table.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows))
    model=dict(version='MR03')
    result={}
    for role in ['return','lead']:
        data=[r for r in rows if r['role']==role]
        training=[r for r in data if r['split']=='train']
        prior=float(weights(training)@np.array([r['up'] for r in training])/len(training))
        fits={mode:train(training,mode) for mode in ('full','harmony','incoming')}
        model[role]=fits['full']
        report=result[role]=dict(prior=prior,train_size=len(training))
        groups={k:[r for r in data if r['split']==k] for k in ('dev','test','keyboard')}
        held=groups['test']
        signatures={(r['before'],r['host'],r['after'],r['bass']) for r in training}
        groups['new_context']=[r for r in held if
            (r['before'],r['host'],r['after'],r['bass']) not in signatures]
        if role=='return':
            groups['stable']=[r for r in held if r['stable']]
            groups['longer']=[r for r in held if r['attacks']>3]
            control=list(midi())
            for j in range(1,6):
                groups[f'midi{j}']=[r for r in control if r['work']==j]
            test=groups['midi5']
            groups['midi5_strict']=[r for r in test if r['strict']]
            groups['midi5_no_future']=[dict(r,after=None) for r in test]
            groups['midi5_short']=[r for r in test if r['kind']=='return']
            groups['midi5_long']=[r for r in test if r['kind']=='shake']
            for r in held:
                p=upper(model,r['host'],r['bass'],r['before'],r['after'])
                assert abs(p-1/(1+math.exp(-float(matrix([r],'full')[0]@model[role]))))<1.e-10
        for k,part in groups.items():
            report[k]=v=score(part,fits,prior)
            print(role,k,len(part),{m:round(x,3) for m,x in v.get('loss',{}).items()})
    result['endings']=endings()
    model['terminal_switch']=result['endings']['rate']
    print('endings',result['endings'])
    save(OUT/'neighbors.json',model)
    result['sha256']={str(p.relative_to(ROOT)):sha(p) for p in [
        OUT/'neighbors.json',OUT/'PLAN.md',table,HERE/'neighbors.py',Path(__file__),
        OUT/'acoustic/results.json',OUT/'midi/neighbors.jsonl',WORK/'signs20/extract.py',
        WORK/'v20/corpus20/clavecin.zip',WORK/'v20/corpus20/concerts.zip']}
    save(OUT/'scores.json',result)


if __name__=='__main__':fit()
