"""One historical archive pass. Emit categorical decision summaries only."""
from collections import Counter,defaultdict
from fractions import Fraction as Q
from hashlib import sha256
from pathlib import Path
import json,sys,xml.etree.ElementTree as ET
D=Path(__file__).resolve().parent
ROOT=D.parents[2]
OUT=ROOT/'local/round056/rolls'
sys.path.insert(0,str(ROOT))
from pretrain.round054.rhythm import scan
from pretrain.round025.dances import sources
from pretrain.specials.left.extract import read_mxl
PINS={'pretrain/round054/rhythm/scan.py':'72ff9ca9e13b3f6ace94d0a868fa9bbab7fc4158e31c41bb944903c09c18c879',
      'pretrain/specials/left/extract.py':'536c5fd3666de2687e1d545e531eade7ec20ecd7d4ac23b9e64c984d361a1c08',
      'pretrain/round025/dances/sources.py':'ea826338a7aac3d145ff29aa210d0bc5746387202fa2babbed07ed9e62b8ade4'}
def grip(seq):
    k=sorted(set(seq))
    if len(k)!=3 or k[2]-k[0]>12:return False
    a,b=k[1]-k[0],k[2]-k[1]
    return min(a,b)>=2 and max(a,b)>=3 and len(set(x%12 for x in k))==3

def shape(entries,t):
    keys=[n.key for n in entries]
    if len(keys)==3 and all(n.on==t and n.end==t+1 for n in entries) and grip(keys):
        return 'compact'
    if (len(keys)==4 and all(n.on==t+Q(i,4) and n.end==t+Q(i+1,4) for i,n in enumerate(entries))
            and all(a!=b for a,b in zip(keys,keys[1:])) and grip(keys)):
        return 'broken'
    return 'other'

def windows(notes,banned,sums):
    starts=defaultdict(list)
    for n in notes:starts[n.on].append(n)
    times=sorted(starts)
    active=[]
    for i,t in enumerate(times):
        active=[n for n in active if n.end>t]+starts[t]
        upper=[n for n in active if n.staff==1]
        if not upper or any(n.on<t for n in upper):continue
        head=upper[0]
        if head.beat<0 or head.beat%1 or head.beat+1>head.meter:continue
        sums['fresh']+=1
        if head.bar in banned:
            sums['arpeggio_bar']+=1
            continue
        j=i+1
        while j<len(times) and times[j]<t+1:
            upper.extend(n for n in starts[times[j]] if n.staff==1)
            j+=1
        if any(n.bar!=head.bar or n.segment!=head.segment or n.grace or n.reject or n.signs or n.end<=n.on for n in upper):
            sums['marked_or_unclear']+=1
            continue
        until=t
        for n in upper:
            if n.on>until:break
            until=max(until,n.end)
        if until<t+1:
            sums['gap']+=1
            continue
        kind=shape(upper,t)
        sums[kind]+=1
        low=[n for n in active if n.staff==2 and n.reject in ('','tie')]
        floor=min((n.key for n in low),default=None)
        fresh=any(n.key==floor and n.on==t and not n.reject for n in low)
        yield dict(t=t,kind=kind,seg=head.segment,beat=head.beat,meter=head.meter,
                   floor=floor,fresh=fresh,keys=[n.key for n in upper])

def paired(a,b):
    return bool(a and b['t']==a['t']+1 and b['seg']==a['seg'] and b['meter']==a['meter'])

def observations(cells,sums):
    old=None
    age=0
    for now in cells:
        if not paired(old,now):
            age=0
        else:
            a,b=old['kind'],now['kind']
            sums[a+'_'+b]+=1
            if a=='broken':
                keys=old['keys']
                unique=sorted(set(keys))
                rank=''.join(str(unique.index(k)) for k in keys)
                move=None if None in (old['floor'],now['floor']) else abs(now['floor']-old['floor'])
                prev=frozenset(k%12 for k in keys)
                other=frozenset(k%12 for k in now['keys'])
                flags=(now['beat']==0,now['beat']+1==now['meter'],now['meter']<4,
                       move is None,move in (1,2),move is not None and move>2,now['fresh'],
                       age>=2,age>=3,rank in ('0121','1210','2101','1012'),prev in scan.TRIADS,
                       rank[-1]=='1',keys[-1]>keys[-2],unique[-1]-unique[0]>=8)
                assert age>=1
                yield ''.join(str(int(v)) for v in flags),b,int(b!='other' and prev!=other)
        old=now
        age=age+1 if now['kind']=='broken' else 0

def main():
    for path,h in PINS.items():assert sha256((ROOT/path).read_bytes()).hexdigest()==h
    members={r['member']:(r,k) for r,k in scan.selection()}
    assert len(members)==157 and len({k for _,k in members.values()})==114
    report=defaultdict(Counter)
    groups=defaultdict(Counter)
    errors={}
    for i,((row,k),raw) in enumerate(sources.members(sources.MXL,members),1):
        assert sha256(raw).hexdigest()==row['sha256']
        try:
            notes,staff=read_mxl(raw,Counter())
            assert staff==2
        except (ValueError,AssertionError,TypeError) as e:
            errors[row['file']]=type(e).__name__
            continue
        ms=ET.fromstring(sources.xml_bytes(raw)).findall('part/measure')
        # Conservatively omit entire measures with an upper printed arpeggio.
        forbidden={i for i,m in enumerate(ms,1) if any(n.findtext('staff')=='1' and
                   n.find('notations/arpeggiate') is not None for n in m.findall('note'))}
        sums=report[k]
        sums['editions']+=1
        rows=groups[k]
        rows.update('|'.join((f,y,str(h))) for f,y,h in observations(windows(notes,forbidden,sums),sums))
        assert rows.total()==sum(sums['broken_'+kind] for kind in ('broken','compact','other'))
        if i%40==0:print(i,flush=True)
    result=dict(groups=groups,report=report,pins=PINS,errors=errors)
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'counts.json').write_text(json.dumps(result,sort_keys=True)+'\n')
    print('groups',len(groups),'errors',errors)
    for split in ('fit','test','external'):
        print(split,sum((r for k,r in report.items() if k.split('|')[0]==split),Counter()))
if __name__=='__main__':main()
