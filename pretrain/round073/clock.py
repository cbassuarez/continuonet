"""Move the bass clock. Read the actual moving fingers on both sides of the bar."""
from pathlib import Path
import json, statistics, sys
D = Path(__file__).resolve().parent
L = D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round054.regression import capture as audit
version = sys.argv[1]
assert version in ('069','073','075')
seal = audit.read(D.parent/('round'+version)/'candidate.json')
player = L.parent/('round'+version)/seal['source']
audit.check(player,version,seal['after_sha256'])
import reader, keyaudit, substitution15

def stats(g):
    return dict(n=len(g),median=round(statistics.median(g),2),minimum=round(min(g),2),maximum=round(max(g),2),
                repeated=sum(abs(a-b)<2 for a,b in zip(g,g[2:])),pairs=len(g)-2)

def hear(p):
    raw=reader.verified58(p)
    events,tempo,ppq=keyaudit.decode(raw)
    time=keyaudit.clock(tempo)
    ms=lambda a,b:(time(b)-time(a))/(1000*ppq)
    assert keyaudit.scan(events,tempo,ppq)['passed'] and ppq==960
    assert substitution15.verify(events,tempo,ppq,p['fingering']['assignments'])
    info=p['round024']['performance54']
    out=dict(status=info['status'],reasons=info['attempts'],midi=audit.digest(raw))
    if 'roll' not in info:return out
    roll=info['roll']
    slots=[(v,s) for v,s in zip(p['voicelines'],p['structure'],strict=True) if 'flow54' in v]
    assert len(slots)==roll['count']
    times=[]
    cells=[]
    for v,s in slots:
        start=round(s['t']*960)
        end=round((s['t']+s['d'])*960)
        assert (start,s['b']) in [(t,m) for t,b,m,h in events if h==0]
        hits=[(t,m) for t,b,m,h in events if h==2 and start<=t<end]
        f=v['flow54']
        assert sorted(hits)==sorted(list(zip(f['times'],f['pitches'],strict=True))+[tuple(v)for v in f.get('extra62',[])])
        hits=list(zip(f['times'],f['pitches'],strict=True))
        gaps=[ms(a,b) for (a,_),(b,_) in zip(hits,hits[1:])]
        partners=[dict(index=f['times'].index(t),ms=round(ms(start,t),3),pitch=m)for t,m in f.get('extra62',[])]
        cells.append(dict(stats(gaps),prefix=[round(g,3) for g in gaps[:8]],afterBass=round(ms(start,hits[0][0]),3),partners=partners))
        times.extend(t for t,m in hits)
    gaps=[ms(a,b) for a,b in zip(times,times[1:])]
    assert all(x+y>=146 for x,y in zip(gaps,gaps[1:]))
    assert len(times)==roll.get('groups',roll['attacks']) and 60<min(gaps)<=max(gaps)<=236
    out.update(cells=cells,roll=stats(gaps))
    if 'ending' in info and info['ending']['mode']=='flourish':
        r=p['voicelines'][-1]['ending54']
        assert all((t,m) in [(a,x) for a,b,x,h in events if h==2] for t,m in zip(r['times'],r['pitches'],strict=True))
        out['trill']=stats([ms(a,b) for a,b in zip(r['times'],r['times'][1:])])
    return out

panel=audit.read(D.parent/'round054/trials/panel.json')
wave=panel[22]['jobs']['single']
rows=[]
for sig in ('6/8','3/4'):
    for bpm in (68,80,104,128):
        cfg=dict(wave,meter=sig,bpm=bpm,stroke=dict(mode='wave',event=0,count=2))
        rows.append(dict(sig=sig,bpm=bpm,**hear(reader.chains(**cfg))))
ordinary={k:hear(reader.chains(**panel[i]['jobs']['single'])) for i,k in ((8,'circle'),(22,'wave'))}
prefixes=[r['cells'][0]['prefix'] for r in rows if r.get('cells')]
deltas=[round(max(gs)-min(gs),3) for gs in zip(*prefixes,strict=True)]
result=dict(checkpoint=seal['checkpoint'],rows=rows,ordinary=ordinary,prefixRangeMs=deltas)
if version in ('073','075'):
    from r062 import law62
    import numpy as np
    # First seed in this range to ask for a partner by the ninth stroke of a single line.
    def wants(s):
        draw=np.random.default_rng([s,0,62236]).random(9)
        return any(draw[j]<law62.forecast('0'*j) for j in range(3,9))
    seed=next(s for s in range(623000,624000) if wants(s))
    for sig in ('6/8','3/4'):
        for bpm in (68,80,104,128):
            cfg=dict(wave,seed=seed,meter=sig,bpm=bpm,stroke=dict(mode='wave',event=0,count=2))
            result.setdefault('grouped',[]).append(dict(seed=seed,sig=sig,bpm=bpm,**hear(reader.chains(**cfg))))
    print(seed,[r.get('cells',[{}])[0].get('partners',[])[:1] for r in result['grouped']])
(D/('clock'+version+'.json')).write_text(json.dumps(result,indent=1)+'\n')
print(version,len(prefixes),deltas,[(k,r['roll']) for k,r in ordinary.items()])
if version in ('073','075'):
    assert len(prefixes)==len(rows) and max(deltas)<2.5
    for r in rows+list(ordinary.values()):
        assert r['roll']['median']<100 and all(c['afterBass']>0 for c in r['cells'][1:])
    assert ordinary['wave']['trill']['median']<95
