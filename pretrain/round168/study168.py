"""Independent exercise panel, evaluated in isolated mounted R165 processes."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json,sys,time
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from play168 import play,mount,L
from corpus168 import rows,identity

def digest(a):
    return sha256(json.dumps(a,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def merged(rows,length):
    stop=0;total=0
    for a,b in sorted(rows):
        a,b=max(0,a,stop),min(length,b)
        if b>a:total+=b-a;stop=b
    return total

def profile(rows,length,base):
    fifth,sixth=[],[]
    delta=base%12
    for a,b,m,h,*_ in rows:
        if h!='R':continue
        iv=(m-delta)%12
        if iv==7:fifth.append((a,b))
        if iv in (8,9):sixth.append((a,b))
    five,six,both=(merged(k,length)for k in (fifth,sixth,fifth+sixth))
    return dict(five=five,six=six,sixOnly=both-five,half=2*(both-five)>=length,
                alone=bool(not five and six),full=bool(six==length and not five))

def collect(fn,tag,cfg,i):
    import figcheck,reader,keyaudit,substitution15
    r,p=play(fn,cfg)
    if p is None:return dict(id=tag,seed=cfg['seed'],**r)
    assert cfg['seed']==r['seed']==p['seed']
    decoded=keyaudit.decode(reader.verified24(p))
    hand=p['fingering']['assignments']
    assert substitution15.verify(*decoded,hand)
    scan=keyaudit.scan(*decoded)
    assert scan['passed']
    assert len(r['notes'])==len(hand)==len(decoded[0])
    fi=figcheck.check(p['expanded'],p['sig'],p['events'],.01)
    cp=p['counterpoint']
    bad=[len(cp['parallels']),len(cp['unprepared']),sum(x[-1] is None for x in cp['required_motion']),
         len(fi['misses']),int(not fi['bass']['pitches_and_onsets_match'])]
    slips=[s for s in p['structure']if s['event']==i]
    s=slips[0]
    row=r['bass']
    a,b=row[i],(row[i+1]if i+1<len(row)else r['length'])
    ms=lambda t:round(1000*(t-a))
    notes=[(ms(t),ms(u),m,h['hand'],h['kind'],h['i'])for (m,t,u,k),h in zip(r['notes'],p['actions'],strict=True)if t<b and u>a]
    right=[h for h in p['actions']if h['hand']=='R']
    lower=[h for h in p['actions']if h['hand']=='L']
    seq=[s['voicing']for s in p['structure']]
    return dict(id=tag,seed=r['seed'],midi=r['sha256'],proof=bad,hits=fi['hits'],hands=digest(hand),
                count=len(hand),rh=len(right),lh=len(lower),left=digest(lower),bass=digest(p['bass']),
                curve=digest(row),last=digest([(h['m'],h['on'],h['end'])for h in right if h['event']==len(row)-1]),
                guide=seq,ritard=p['round024']['cadences']['style'],grip=s['voicing'],pc=s['pcs'],role=s['role'],
                extra=any(m%12 not in s['pcs']for m in s['voicing']),b=s['b'],events=len(row),
                length=ms(b),notes=notes,**profile(notes,ms(b),s['b']))

def report(data):
    ok=[d for d in data if 'midi'in d]
    return dict(total=len(data),ok=len(ok),failed=Counter(d['error'].split(':')[0]for d in data if 'error'in d),
        checks=[sum(x) for x in zip(*(d['proof']for d in ok))],
        **{x:sum(d[x]for d in ok)for x in ('extra','half','alone','full','rh','lh','count','hits')},
        noFifth=sum(not d['five']for d in ok),movingSixths=sum(0<d['six']<d['length']/2 for d in ok))

def compare(base,data):
    assert [d['id']for d in base]==[d['id']for d in data]
    paired=list(zip(base,data,strict=True))
    plus=lambda a,b:[x['id']for x,y in paired if ('midi'in x)==a and ('midi'in y)==b]
    ok=[(x,y)for x,y in paired if 'midi'in x and 'midi'in y]
    return dict(lost=plus(True,False),new=plus(False,True),
        different={k:sum(x[k]!=y[k]for x,y in ok)for k in ('midi','hands','guide','grip','left','bass','curve','last')},
        collateral=sum(x['midi']!=y['midi']and not x['extra']for x,y in ok),
        newProof={x['id']:y['proof']for x,y in ok if any(t>u for t,u in zip(y['proof'],x['proof']))},
        newExtra=[x['id']for x,y in ok if y['extra']and not x['extra']],
        newHalf=[x['id']for x,y in ok if y['half']and not x['half']])

def main(split,mode,v='165'):
    from contextlib import nullcontext
    spec,fn=mount(v,staged=mode=='staged')
    start=time.monotonic()
    if mode in ('base','staged'):ctx=nullcontext()
    else:
        from pilot168 import intervention
        ctx=intervention(mode)
    out=[]
    with ctx:
        for tag,c,i in rows(split):
            out.append(collect(fn,tag,c,i))
            if len(out)%16==0:print(split,mode,len(out),tag,round(time.monotonic()-start,1),flush=True)
    prefix=split+'-' + (v+'-' if v!='165' else '')
    p=L/(prefix+mode+'.json')
    p.write_text(json.dumps(out,separators=(',',':')))
    out=json.loads(p.read_bytes())
    print(json.dumps(report(out)),flush=True)
    if mode!='base':
        print(json.dumps(compare(json.loads((L/(prefix+'base.json')).read_bytes()),out)),flush=True)

if __name__=='__main__':main(*sys.argv[1:])
