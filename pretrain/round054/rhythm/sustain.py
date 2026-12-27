"""Secondary counts for sustained cells and their boundaries. No refitting."""
import json, math, sys
from hashlib import sha256
from pathlib import Path
from collections import Counter,defaultdict
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from scan import isolated, tally, selection, sources, read_mxl, DATA
from fit import get, law, orbit

def match(profile,shape):
    return any((shape*6)[k:k+len(profile)]==profile for k in range(len(shape)))

def type_of(ks):
    grip=sorted(set(ks))
    if len(grip) not in (3,4) or max(grip)-min(grip)>12:
        return
    if len(grip)==4 and grip[-1]-grip[0]!=12:
        return
    a,b=grip[1]-grip[0],grip[2]-grip[1]
    if min(a,b)<2 or max(a,b)<3 or len(set(k%12 for k in grip))!=3:
        return
    pattern=''.join(str(grip.index(k)) for k in ks)
    if len(grip)==4:
        return 'octave' if match(pattern,'012321') else None
    for name,shape in [('wave','0121'),('circle','012'),('reverse','210'),('fan','102012')]:
        if match(pattern,shape):
            return name
    return 'other'

def counts(notes):
    upper=isolated(notes)
    last={}
    result=Counter()
    for t,(n,floor) in upper.items():
        d=n.end-t
        if d<=0 or 1/d not in (2,3,4,6,8):
            continue
        for size in (6,8,12):
            if n.beat<0 or n.beat%(d*size) or n.beat+d*size>n.meter:
                continue
            seq=[upper.get(t+d*i,(None,None))[0] for i in range(size)]
            if not all(a and a.end-a.on==d and a.bar==n.bar for a in seq):
                continue
            ks=[a.key for a in seq]
            if any(x==y for x,y in zip(ks,ks[1:])):
                continue
            mode=type_of(ks)
            if not mode:
                continue
            pcs=frozenset(k%12 for k in ks)
            key=size,int(1/d)
            name=(size,int(1/d),mode)
            result[name+('cell',)]+=1
            if key in last:
                end,seg,classes,prev,prior,base=last[key]
                if end==t and seg==n.segment and pcs!=classes:
                    result[name+('change',)]+=1
                    if prev==mode and prior!=ks[0]:
                        result[name+('same_mode',)]+=1
                        if None not in (base,floor) and floor!=base:
                            result[name+('same_mode_floor',)]+=1
            last[key]=t+d*size,n.segment,pcs,mode,ks[-1],floor
    return result

def aggregate():
    checks=defaultdict(Counter)
    total=defaultdict(Counter)
    works=defaultdict(set)
    speeds=defaultdict(Counter)
    for (row,k),raw in sources.members(sources.MXL,{row['member']:(row,k) for row,k in selection()}):
        assert sha256(raw).hexdigest()==row['sha256']
        notes,_=read_mxl(raw,Counter())
        checks[k].update(tally(notes))
        split=k.split('|')[0]
        for (size,rate,mode,test),n in counts(notes).items():
            grid='rate8' if rate==8 else 'primaryRates'
            path=f'{split}.{grid}.{size}.{mode}'
            total[path][test]+=n
            works[path,test].add(k)
            if test=='cell':
                speeds[path][rate]+=n
    d=json.loads((DATA/'counts.json').read_text())
    assert checks==d['groups']
    return {p:dict(quarter=dict(sorted(speeds[p].items())),
            **{t:[n,len(works[p,t])] for t,n in sorted(v.items())}) for p,v in sorted(total.items())}

def validate():
    out={}
    pop=json.loads((HERE/'rhythm54.json').read_text())
    wave={k:v for k,v in pop['contour'].items() if orbit(k)=='0121'}
    assert len(wave)==4
    m=sum(wave.values())
    data=json.loads((DATA/'counts.json').read_text())['groups']
    for split in ('fit','test','external'):
        by=get(data,split,'broad',4,'change')
        _,seq=law(by)
        same=defaultdict(lambda:defaultdict(Counter))
        pr=Counter()
        alt=Counter()
        rates=Counter()
        for c,g,n,w,r,x,y in seq:
            if x in wave and y in wave:
                same[c][g][r,x,y]+=n
            p=pop['contour'][y]
            pr['marginal']-=w*math.log(p)
            pr['half_copy']-=w*math.log(.5*p+.5*(x==y))
            a=n/by[c][g].total()/sum(len(b) for b in by.values())
            alt['waves']+=a*(y in wave)
            alt['same']+=a*(x==y)
            rates[r]+=a
        ws,restricted=law(same)
        specific=Counter()
        for c,g,n,w,r,x,y in restricted:
            p=wave[y]/m
            specific['marginal']-=w*math.log(p)
            specific['half_copy']-=w*math.log(.5*p+.5*(x==y))
            specific['uniform']+=w*math.log(4)
        out[split]=dict(portable_loss=pr, waves_both=ws['transitions'],wave_groups=ws['groups'],
                        wave_loss=specific if restricted else None, equal_work=dict(alt,rates=rates))
    return out

if __name__=='__main__':
    out=dict(validation=validate(), extended=aggregate())
    (HERE/'sensitivity.json').write_text(json.dumps(out,indent=1,sort_keys=True)+'\n')
    print(json.dumps(out,indent=1))
