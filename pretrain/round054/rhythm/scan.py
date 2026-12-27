"""Count short contour classes in approved written sources. No notes are retained."""
from collections import Counter, defaultdict
from fractions import Fraction as Q
from hashlib import sha256
from pathlib import Path
import json, sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DATA = ROOT / "local/round054/rhythm"
sys.path.insert(0, str(ROOT))
from pretrain.specials.left.extract import read_mxl
from pretrain.round025.dances import sources

TRIADS = {frozenset((root, (root+a)%12, (root+b)%12))
          for root in range(12) for a,b in ((4,7),(3,7),(3,6),(4,8))}

def selection():
    raw = (ROOT / 'pretrain/round026/banks/editions.json').read_bytes()
    assert sha256(raw).hexdigest()=='d2c2420b396d4f973eda5dccada503e722f1ce77af7d1c0622dc7b7b110b784b'
    for row in json.loads(raw):
        if 'member' not in row or 'reject' in row:
            continue
        g = row['group']
        if g.startswith('id-') or g in ('BWV549','BWV906'):
            continue
        assert row['license'] in ('cc-zero','publicdomain')
        comp = next(v for k,v in [('BWV','Bach'),('HWV','Handel'),('K','Scarlatti'),
                    ('BuxWV','Buxtehude'),('Rameau','Rameau')] if g.startswith(k))
        split = 'external' if row['split']!='train' else ('test' if int(sha256(g.encode()).hexdigest(),16)%5==0 else 'fit')
        assert (split=='external') == (comp in ('Buxtehude','Rameau'))
        yield row, '|'.join((split,comp,g))

def isolated(notes):
    # Sweep active notes for strict upper isolation and actual lower floor.
    rows = defaultdict(list)
    for n in notes:
        rows[n.on].append(n)
    active = []
    upper = {}
    for t, ns in sorted(rows.items()):
        active = [n for n in active if n.end>t] + ns
        staff = [n for n in active if n.staff==1]
        if len(staff)!=1:
            continue
        n = staff[0]
        if n.on!=t or n.reject or n.signs or n.grace:
            continue
        base = min((n.key for n in active if n.staff==2 and n.reject in ('','tie')), default=None)
        upper[t] = n, base
    # An overlap ending before the next attack must still exclude this cell.
    nxt = None
    for t in sorted((t for t,ns in rows.items() if any(n.staff==1 for n in ns)), reverse=True):
        if t in upper and nxt is not None and upper[t][0].end>nxt:
            del upper[t]
        nxt=t
    return upper

def tally(notes):
    upper = isolated(notes)
    counts = Counter()
    last={}
    for t,(n,base) in upper.items():
        d = n.end-t
        if d<=0 or 1/d not in (2,3,4,6):
            continue
        rate=int(1/d)
        for size in (3,4,6):
            if n.beat<0 or n.beat%(d*size) or n.beat+d*size>n.meter:
                continue
            seq = [upper.get(t+d*i,(None,None))[0] for i in range(size)]
            if not all(x and x.end-x.on==d and x.bar==n.bar for x in seq):
                continue
            ks = [x.key for x in seq]
            grip = sorted(set(ks))
            if len(grip)!=3 or grip[2]-grip[0]>12 or any(a==b for a,b in zip(ks,ks[1:])):
                continue
            a,b=grip[1]-grip[0],grip[2]-grip[1]
            pcs=frozenset(k%12 for k in grip)
            if len(pcs)!=3 or min(a,b)<2 or max(a,b)<3:
                continue
            p=''.join(str(grip.index(k)) for k in ks)
            for family in ['broad']+(['triad'] if pcs in TRIADS else []):
                key=family,size,rate
                counts[f'{family}/{size}/{rate}/cell/{p}']+=1
                if key in last:
                    end,seg,prev,prevbase,classes = last[key]
                    if end==t and seg==n.segment and classes!=pcs:
                        counts[f'{family}/{size}/{rate}/change/{prev}/{p}']+=1
                        if None not in (prevbase,base) and prevbase!=base:
                            counts[f'{family}/{size}/{rate}/floor/{prev}/{p}']+=1
                last[key]=t+d*size,n.segment,p,base,pcs
    return counts

def main():
    DATA.mkdir(parents=True, exist_ok=True)
    result=defaultdict(Counter)
    members={row['member']:(row,k) for row,k in selection()}
    print('approved',len(members),flush=True)
    excluded={}
    for i,((row,k),raw) in enumerate(sources.members(sources.MXL,members),1):
        assert sha256(raw).hexdigest()==row['sha256']
        try:
            notes,staff=read_mxl(raw,Counter())
        except (ValueError,AssertionError,TypeError) as e:
            excluded[row['file']]=type(e).__name__
            continue
        result[k].update(tally(notes))
        if i%30==0:
            print(i,flush=True)
    data={'groups':result,'excluded':excluded, 'editions':len(members)}
    (DATA/'counts.json').write_text(json.dumps(data,sort_keys=True)+'\n')
    print('complete',len(result),excluded)
if __name__=='__main__':
    main()
