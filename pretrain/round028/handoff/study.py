"""Recreate the two captured R028 segment joins and measure exact silence bounds."""
import os,sys,json
from pathlib import Path
from hashlib import sha256

HERE=Path(__file__).resolve().parent
SRC=HERE.parent
PLAYER=Path(sys.argv[1]).resolve()
LIVE='da9a8f25eacd5e9c1bbc1f4a88922e8a07f8cc2a37803002f474a92be42a5382'
OLD='78639073fb3a8b67dbd47a18810e488419f2da3b543d8b374329ccc54c1408f8'
PPQ=960
MS=PPQ*1000
if not __debug__:
    raise RuntimeError('Run with assertions enabled')


def read(path,digest=None):
    raw=path.read_bytes()
    if digest:
        assert sha256(raw).hexdigest()==digest
    return json.loads(raw)


live=read(SRC/'live.json',LIVE)
prev=read(SRC/'playback.json',OLD)
meta=read(PLAYER/'r028/manifest.json')
assert meta['sha256']==live['checkpoint']==sha256(json.dumps(meta['files'],sort_keys=True).encode()).hexdigest()
assert all(sha256((PLAYER/name).read_bytes()).hexdigest()==lock for name,lock in meta['files'].items())
os.chdir(PLAYER)
sys.path.insert(0,str(PLAYER))
import reader,keyaudit,fingers15,substitution15
from r024.ledger24 import fingerprint


def note(n):
    return n['tick'],n['end'],n['pitch'],n['track']


def decode(rows,tempo):
    return sorted(map(note,rows)),tempo,PPQ


def render(config):
    c=dict(config)
    assert c.pop('silent')==[] and c.pop('florid')==1 and c.pop('tries')==4
    school=c.pop('school')
    p=reader.chains(**c,rh_options={'school':school})
    midi=reader.verified28(p)
    raw=keyaudit.decode(midi)
    assert raw[2]==PPQ and keyaudit.scan(*raw)['passed']
    assert substitution15.verify(*raw,p['fingering']['assignments'])
    assert reader.performance(p)['midi']==sha256(midi).hexdigest()
    return p,raw


def segment(item):
    p,(_,tempo,_)=render(item['config'])
    assert p['round024']['sha256']==item['sha256'] and p['seed']==item['seed']
    opt=item['opts']
    stay=opt['count']*opt['rounds']
    cut=round(PPQ*(p['length'] if opt['last'] else p['bass'][stay][1]))
    time=keyaudit.clock(tempo)
    notes=[]
    clipped=[]
    for row in p['fingering']['assignments']:
        a,b,m,h=note(row)
        if not opt['last'] and time(cut)-time(a)<=10*MS:
            continue
        if b>cut:
            clipped.append(dict(pitch=m,end=b,cut=cut))
        n=dict(row,end=min(b,cut))
        if 'transfer' in n:
            assert n['transfer']['end']<=n['end']
        notes.append(n)
    t=[(k,u) for k,u in tempo if k<cut]
    assert keyaudit.scan(*decode(notes,t))['passed']
    positions=[round(PPQ*p['bass'][i][1]) for i in range(opt['count']-1,stay,opt['count'])]
    return dict(tempo=t,rows=notes,cut=cut,positions=positions,
                evidence=dict(seed=p['seed'],source=item['sha256'],kept=len(notes),cut=cut,
                              clipped=clipped,retained_fingerprint=fingerprint(notes),
                              verified_before_cut=True,verified_after_cut=substitution15.verify(*decode(notes,t),notes)))


def clockrows(rows,time):
    def stamp(n):
        tr=n.get('transfer')
        return (time(n['tick']),time(n['end']),n['pitch'],n['track'],n['finger'],n['hand'],
                (time(tr['start']),time(tr['end']),tuple(tr['fingers'])) if tr else None)
    return [stamp(n) for n in rows]


def joined(first,second,delay):
    # Encode the silent interval as a short exact integer tempo map, then
    # restore the complete second clock from its own first tick.
    start=first['cut']
    tempo=first['tempo'][:]
    gap=delay
    while gap:
        part=min(gap,0xffffff)
        tempo.append((start,part))
        gap-=part
        start+=1
    tempo.extend((start+t,u) for t,u in second['tempo'])
    rows=first['rows'][:]
    future=[]
    for r in second['rows']:
        n=dict(r,tick=start+r['tick'],end=start+r['end'])
        if 'transfer' in n:
            tr=r['transfer']
            n['transfer']=dict(tr,start=start+tr['start'],end=start+tr['end'])
        future.append(n)
    time=keyaudit.clock(tempo)
    origin=time(start)
    assert origin==keyaudit.clock(first['tempo'])(first['cut'])+delay
    for section,actual,offset in [(first,rows,0),(second,future,origin)]:
        assert clockrows(actual,lambda t:time(t)-offset)==clockrows(section['rows'],keyaudit.clock(section['tempo']))
    return rows+future,tempo,start


def segments(rows):
    # Each owner supplies one segment or two overlapping contacts on one key.
    out=[]
    for i,n in enumerate(rows):
        if 'transfer' in n:
            tr=n['transfer']
            out.extend([(i,dict(n,end=tr['end'])),(i,dict(n,tick=tr['start'],finger=tr['fingers'][1]))])
        else:
            out.append((i,n))
    return out


def transfers(rows,tempo):
    time=keyaudit.clock(tempo)
    raw=sorted(map(note,rows))
    expected=substitution15._options(raw,time,MS,tempo)
    seen=[]
    windows=[]
    for n in rows:
        if 'transfer' not in n:
            continue
        tr=n['transfer']
        x,y=tr['start'],tr['end']
        a,b,m,h=note(n)
        f,g=tr['fingers']
        assert h==2 and f==n['finger'] and abs(f-g)==1
        assert time(b)-time(a)>350*MS and 35*MS<=time(y)-time(x)<=45*MS
        assert time(x)-time(a)>=140*MS and time(b)-time(y)>=140*MS
        assert not any(time(x)-35*MS<time(t)<=time(y)+35*MS for t,_,_,hand in raw if hand==2)
        assert not any(x<e and y>s for s,e in windows)
        windows.append((x,y))
        selected=expected.get(raw.index(note(n)))
        seen.append(dict(pitch=m,tick=a,end=b,fingers=[f,g],original=[x,y],selected=selected,
                         dual_ms=(time(y)-time(x))/MS,after_ms=(time(b)-time(y))/MS))
    return seen


def physical(rows,tempo):
    # Diagnostic only. Enforce the original recorded exchange instead of
    # regenerating a center from the newly truncated duration.
    transfers(rows,tempo)
    live=[]
    time=keyaudit.clock(tempo)
    for i,r in sorted(segments(rows),key=lambda pair: note(pair[1])):
        live=[(j,s) for j,s in live if time(s['end'])+1100*MS>time(r['tick'])]
        if not fingers15.verify([note(r)],tempo,PPQ,[r]):
            return False
        for j,s in live:
            if j!=i and not fingers15.verify([note(s),note(r)],tempo,PPQ,[s,r]):
                return False
        live.append((i,r))
    return True


def bound(first,second):
    """Necessary delay under fixed hands. A full key scan also checks adjacent chords."""
    previous=keyaudit.clock(first['tempo'])
    following=keyaudit.clock(second['tempo'])
    cut=previous(first['cut'])
    limits=[]
    for a in first['rows']:
        for b in second['rows']:
            if a['pitch']!=b['pitch']:
                continue
            for reason,required,origin in [('key release',keyaudit.MIN_RELEASE_MS,a['end']),
                                          ('key retrigger',keyaudit.MIN_ATTACK_MS,a['tick'])]:
                available=cut-previous(origin)+following(b['tick'])
                value=required*MS-available
                if value>0:
                    limits.append((value,reason,a['pitch'],b['pitch'],a['finger'],b['finger'],available/MS))
    for _,a in segments(first['rows']):
        for _,b in segments(second['rows']):
            t,u,p,h=note(a)
            x,_,q,k=note(b)
            gap=cut-previous(u)+following(x)
            attacks=cut-previous(t)+following(x)
            def need(reason,extent,available):
                value=extent*MS-available
                if value>0:
                    limits.append((value,reason,p,q,a['finger'],b['finger'],available/MS))
            if a['hand']!=b['hand']:
                continue
            f,g=a['finger'],b['finger']
            if f==g:
                need('same finger interval',120,attacks)
                need('same finger flight',24+abs(fingers15.pos(p)-fingers15.pos(q)),gap)
            else:
                i,j=sorted((f,g))
                span=(q-p)*(1 if h==2 else -1)*(1 if f<g else -1)
                cross=(0,0,5,4,3,1)[j] if i==1 else 2
                need('crossing or extension',8*max(0,-cross-span,span-fingers15.MAX[i][j]-1),gap)
    return sorted(limits,reverse=True)


def check(pair,delay,solve=False):
    rows,tempo,start=joined(*pair,delay)
    d=decode(rows,tempo)
    scan=keyaudit.scan(*d)
    out=dict(keys=scan['passed'],original=substitution15.verify(*d,rows),physical=physical(rows,tempo))
    if solve:
        alt=substitution15.solve(*d)
        out['replanned']=alt['passed'] and substitution15.verify(*d,alt['assignments'])
    return out


def test(label,row):
    pair=[segment(v) for v in row['winners']]
    a,b=pair
    for section in pair:
        assert physical(section['rows'],section['tempo'])
    rows,tempo,start=joined(a,b,0)
    time=keyaudit.clock(tempo)
    errors=[abs(time(t)/(1000*MS)-r['time']) for t,r in
            zip(a['positions']+[start+x for x in b['positions']],row['arrivals'],strict=True)]
    baseline=prev['joins'][label]
    d=decode(rows,tempo)
    assert len(rows)==baseline['contacts'] and max(errors)==baseline['seconds_error']<1e-6
    assert [n['pitch'] for n in a['evidence']['clipped']]==baseline['truncated']
    assert keyaudit.scan(*d)['violations']==baseline['violations']
    assert substitution15.solve(*d)['failures']==baseline['failures']
    assert substitution15.verify(*d,rows)==baseline['original_fingers']==False
    necessary=bound(a,b)
    lower=necessary[0][0]
    grid=[check(pair,ms*MS,True) for ms in range(151)]
    def first(name):
        return next((i for i,v in enumerate(grid) if v['keys'] and v[name]),None)
    minimum={k:first(k) for k in ('keys','original','physical','replanned')}
    exact=check(pair,lower)
    prior=check(pair,lower-1)
    assert exact['keys'] and exact['physical'] and not (prior['keys'] and prior['physical'])
    assert minimum['physical']==(lower+MS-1)//MS
    assert minimum['original']==(minimum['physical'] if a['evidence']['verified_after_cut'] else None)
    full=dict(row['winners'][0]['config'],passes=3,finish=row['winners'][1]['config']['finish'])
    p,raw=render(full)
    control=dict(seed=p['seed'],contacts=len(raw[0]),midi=p['round024']['sha256'],
        verified=True,approaches=[dict(event=v['event'],degree=v['degree'],faults=v['faults'])
                                   for v in p['round024']['details']['approaches']])
    report=dict(segments=[v['evidence'] for v in pair],zero=grid[0],seconds_error=max(errors),
                transfers=transfers(rows,tempo),bound_ms=lower/MS,numerator=lower,
                limiting=necessary[:4],exact=exact,one_unit_short=prior,
                first_ms=minimum,control=control,samples={m:grid[m] for m in (20,40,60,80,100,150)})
    print(label,minimum,necessary[:2],report['transfers'],flush=True)
    return report


if __name__=='__main__':
    report=dict(checkpoint=meta['sha256'],source=LIVE,reference=OLD,units_per_ms=MS,
                results={k:test(k,v) for k,v in live['scores'].items()})
    (HERE/'results.json').write_text(json.dumps(report,indent=1,sort_keys=True,allow_nan=False)+'\n')
