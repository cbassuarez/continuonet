"""Performer-balanced timing. --collect requires the local audio onset scans.
Default rebuild needs only bundled measurements, source indices and V14."""
import json,math,sys
from collections import Counter,defaultdict
from functools import lru_cache
from pathlib import Path
import numpy as np
import beats14,feather13,mic14

BASE=Path('corpus15')
def read(p):return json.loads(Path(p).read_text())
def save(path,obj,indent=None):
    Path(path).write_text(json.dumps(obj,indent=indent,ensure_ascii=False,allow_nan=False,separators=(',',':') if indent is None else None)+'\n')
def collect():
    files={};seen={};skipped={}
    def add(k,group,player,h,seconds,rows):
        if h in seen:
            skipped[k]=seen[h];return
        seen[h]=k
        ticks=set();kept=[]
        for q in rows:
            on=q['on'];m=q['keys'];g=q['gaps']
            assert len(m)==len(on)==len(g)+1>=4 and abs(m[0]-m[1]) in (1,2)
            assert m[2:]==m[:-2] and np.allclose(np.diff(on),g,atol=1e-5)
            assert len(set(on))==len(on) and not ticks.intersection(on)
            ticks.update(on)
            kept.append([on[0],m[0],m[1],g])
        files[k]=dict(group=group,player=player,sha256=h,seconds=seconds,rows=kept)
    for group in ('commons','imslp','magna'):
        path=BASE/group/'index.json'
        entries=read(path)
        for k,meta in sorted(entries.items()):
            if meta['instrument']!='harpsichord':continue
            if group=='magna':
                d=read(Path('../times15',k+'.json'));rows=d['rows']
                meta.update(sha256=d['sha256'],seconds_scanned=d['seconds'],candidates=len(rows))
            else:
                d=read(Path('corpus14/peaks',k+'.json'));rows=list(mic14.candidates(d['events']))
            assert meta['sha256']==d['sha256'],k
            add(k,group,meta['player'],d['sha256'],d['seconds'],rows)
        if group=='magna':save(path,entries,1)
        print(group,len(files),flush=True)
    legacy=read('corpus14/measurements.json')
    by_file=defaultdict(list)
    for d in read('models/beats14.json')['couperin']['donors']:
        k,t=d['source'];r=next(q for q in legacy[k]['rows'] if q['on'][0]==t)
        assert r['gaps']==d['gaps'] and (r['keys'][1]>r['keys'][0])==d['up']
        by_file[k].append(r)
    for k,rows in by_file.items():
        x=legacy[k];add(k,'v14','David Joseph Stith',x['sha256'],x['seconds'],rows)
    save(BASE/'measurements.json',dict(files=files,duplicate_files=skipped))

def fit(data,penalty,balanced):
    # One vote per gesture within player, then equal total mass per
    # player. Keep total observation weight invariant under balancing.
    total=sum(map(len,data.values()));xx=[];yy=[]
    for artist,rows in sorted(data.items()):
        mult=total/(len(data)*len(rows)) if balanced else 1.
        for r in rows:
            g=np.asarray(r['gaps']);n=len(g);scale=math.sqrt(mult/n)
            xx.append(beats14.design(n,r['up'])*scale)
            yy.append((g/g.mean()-1)*scale)
    x=np.vstack(xx);y=np.hstack(yy)
    return np.linalg.solve(x.T@x+penalty*np.eye(x.shape[1]),x.T@y)

def score(rows,weights):
    errors=[]
    for r in rows:
        g=np.asarray(r['gaps']);z=g/g.mean()
        p=np.stack([np.ones_like(z)]+[beats14.predict(len(g),r['up'],w)for w in weights])
        errors.append(np.mean((p-z)**2,axis=1))
    return np.mean(errors,axis=0)

def validate(groups,penalty,earlier,skip=None):
    perf={};votes=[];sizes=[]
    for name,test in sorted(groups.items()):
        fitset={k:v for k,v in groups.items() if k!=name}
        assert name not in fitset
        old=earlier if name!=skip else None
        w=[fit(fitset,penalty,False),fit(fitset,penalty,True)]
        if old is not None:w.append(old)
        loss=score(test,w)
        perf[name]=dict(n=len(test),rmse=np.sqrt(loss).tolist()+([None] if old is None else []))
        votes.append(loss[:3]);sizes.append(len(test))
    held=[v for v in perf.values()if v['rmse'][3] is not None]
    return dict(columns=['even','pooled','balanced','v14'],by_player=perf,
        equal_player_rmse=np.sqrt(np.mean(votes,axis=0)).tolist(),
        equal_gesture_rmse=np.sqrt(np.average(votes,axis=0,weights=sizes)).tolist(),
        excluding_v14_players_rmse=np.sqrt(np.mean(np.square([r['rmse']for r in held]),axis=0)).tolist(),
        balanced_beats_pooled=sum(int(v[2]<v[1])for v in votes))

def train():
    tab=read(BASE/'measurements.json');source=read('models/beats14.json')
    acoustic=defaultdict(list);midi=defaultdict(list);artists=defaultdict(Counter)
    unique=set();signatures=defaultdict(list);hashes=set();sequence={}
    for k,d in sorted(tab['files'].items()):
        assert d['sha256'] not in hashes;hashes.add(d['sha256'])
        player=d['player'];row=artists[player];row.update(tracks=1,seconds=d['seconds'])
        # Flag matching whole-track gesture sequences even when the
        # audio container differs. One repeated short turn is weak evidence.
        sig=tuple((p,q,tuple(g)) for t,p,q,g in d['rows'])
        if len(sig)>=2:
            assert sig not in sequence,(k,sequence.get(sig))
            sequence[sig]=k
        for t,p,q,g in d['rows']:
            z=[(k,round(t+u,5)) for u in np.r_[0.,np.cumsum(g)]]
            assert len(set(z))==len(z) and not unique.intersection(z)
            unique.update(z)
            signatures[(p,q,tuple(g))].append([k,t])
            acoustic[player].append(dict(gaps=g,up=q>p,source=[k,t]))
            row.update(bodies=1,attacks=len(z))
    for r in source['continuo']['donors']:midi[r['source'][1]].append(r)
    model={};output={}
    for name,data,reg in [('acoustic',acoustic,3.),('midi',midi,6.)]:
        model[name]=dict(weights=fit(data,reg,True).tolist(),players=dict(sorted(data.items())))
        output[name]=dict(players=len(data),bodies=sum(map(len,data.values())),attacks=sum(len(r['gaps'])+1 for rows in data.values() for r in rows),
            penalty=reg,by_player={p:len(v)for p,v in sorted(data.items())},weight_per_player=1./len(data))
    output['acoustic'].update(files=len(hashes),counts=artists,duplicate_files=tab['duplicate_files'],
        matching_pitch_gap_signatures=[v for v in signatures.values()if len(v)>1],
        unique_attacks=len(unique),distinct_pitch_gap_signatures=len(signatures))
    output['held_out']=validate(acoustic,3.,source['couperin']['weights'],'David Joseph Stith')
    save('models/beats15.json',model)
    save('results/beats15.json',output,1)
    print({k:{j:v[j] for j in ('players','bodies','attacks')} for k,v in output.items() if 'players'in v})
    print({k:v for k,v in output['held_out'].items()if k!='by_player'})
    model15.cache_clear();pool.cache_clear()

@lru_cache(None)
def model15():return read('models/beats15.json')
@lru_cache(None)
def pool(group,n,up):
    banks=[]
    for player,rows in model15()[group]['players'].items():
        # Condition within player. Longer and rarer gestures cannot
        # silently give a prolific player more influence.
        mass=[math.exp(-1.4*abs(len(r['gaps'])-n)-.58*(up!=r['up'])) for r in rows]
        cdf=np.cumsum(mass);banks.append((cdf/cdf[-1],rows))
    return banks

def sample(school,n,up,rng):
    if school not in ('couperin','continuo'):raise ValueError(school)
    # Subdivide the same uniform variate three times to keep one draw.
    u=float(rng.random());group='acoustic'
    if school=='continuo':
        if u<.65:u/=.65
        else:group='midi';u=(u-.65)/.35
    banks=pool(group,n,bool(up));v=u*len(banks);i=min(int(v),len(banks)-1)
    cdf,rows=banks[i];r=rows[min(int(cdf.searchsorted(v-i)),len(rows)-1)]
    w=model15()[group]['weights'];src=np.asarray(r['gaps'])
    residual=np.log(src/src.mean()/beats14.predict(len(src),r['up'],w))
    curve=beats14.predict(n,up,w)*np.exp(.68*np.clip(feather13._warp(residual,n),-.55,.55))
    return curve/curve.mean(),float(np.median(src)),r['source']
if __name__=='__main__':
    if '--collect' in sys.argv:collect()
    train()
