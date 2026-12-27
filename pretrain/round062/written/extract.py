"""Write only counts of upper-staff grouping histories, plus credit and filtering data."""
from pathlib import Path
from collections import Counter,defaultdict
from hashlib import sha256
from fractions import Fraction as Q
import json,gzip,sys,xml.etree.ElementTree as ET
D=Path(__file__).resolve().parent
ROOT=D.parents[2]
L=ROOT/'local/round062/written'
sys.path.insert(0,str(ROOT))
from pretrain.round056.rolls.extract import PINS,scan,sources,read_mxl
RATES={Q(1,x)for x in (2,3,4,6,8)}
def fingerprint(entries):
    for k in range(len(entries)-16):
        v=entries[k:k+17]
        if v[0]['seg']!=v[-1]['seg']:continue
        top=[r['top']for r in v]
        if len(set(top))<=2:continue
        a,b=v[0]['t'],v[-1]['t']
        sig=tuple((m-top[0],round((r['t']-a)*960/(b-a)))for r,m in zip(v,top))
        yield sha256(repr(sig).encode()).digest()[:16]

def collect(notes,skip,tally):
    onset=defaultdict(list)
    for n in notes:onset[n.on].append(n)
    active=[]
    for t,g in sorted(onset.items()):
        active=[n for n in active if n.end>t]
        upper=[n for n in g if n.staff==1];held=any(n.staff==1 for n in active)
        active.extend(g)
        if not upper:continue
        bass=any(n.staff==2 and n.reject in ('','tie')for n in active)
        keys=sorted(n.key for n in upper)
        a=upper[0]
        if a.bar in skip:reason='arpeggio'
        elif held:reason='overlap'
        elif any(n.reject or n.grace or n.signs or n.end<=n.on or n.bar!=a.bar for n in upper):reason='unclear'
        elif len(keys)>3 or len(set(keys))!=len(keys)or keys[-1]-keys[0]>12:reason='reach'
        else:reason='ok'
        tally[reason]+=1
        yield dict(t=t,seg=a.segment,meter=a.meter,top=keys[-1],bass=bass,size=len(keys),
                ok=reason=='ok',end=max(n.end for n in upper))

def connected(a,b):
    return (a['ok'] and b['ok'] and a['end']==b['t'] and a['seg']==b['seg'] and a['meter']==b['meter']
         and b['t']-a['t']in RATES)

def windows(entries,tally):
    buf=[]
    rate=None
    last=None
    for item in entries:
        if last is None or not connected(last,item):
            buf=[item];rate=None
        else:
            d=item['t']-last['t']
            if d!=rate:
                buf=[last];rate=d
            if len(buf)>=3:
                bits=''.join(str(int(x['size']>1))for x in buf[-8:])
                m=[x['top']for x in buf[-3:]]
                moves=m[-2]!=m[-1]
                if moves and m[0]!=m[1] and not any(int(x)for x in bits[-3:]) and max(m)-min(m)<=12:
                    grip=1+(len(set(m))==3)
                else:grip=0
                two=moves and bits.endswith('00')
                y=int(item['size']>1)
                tally['n']+=1
                tally['joins']+=y
                tally['triples']+=int(item['size']==3)
                tally['rate'+str(rate.denominator)]+=1
                if item['bass']:tally['with_lower']+=1
                if moves:tally['motion']+=1;tally['joined_motion']+=y
                if two:tally['after_two']+=1;tally['joined_two']+=y
                if grip:tally['grip']+=1;tally['joined_grip']+=y
                if len(buf)>=8:tally['lag8']+=1;tally['joined_lag8']+=y
                yield bits+'_'+str(int(moves))+str(grip)+str(y)
            buf.append(item)
            if len(buf)>8:buf=buf[-8:]
        last=item

def summary(groups):
    for split in ['fit','test','external']:
        subset=[v for k,v in groups.items() if k.startswith(split+'|')]
        stat=sum(subset,Counter())
        yield split,dict(catalogues=len(subset),decisions=sum(bool(v['n'])for v in subset),
            with_join=sum(bool(v['joins'])for v in subset),mixed=sum(v['n']>v['joins']>0 for v in subset),
            with_motion_join=sum(bool(v['joined_motion'])for v in subset),stats=stat)

def main():
    assert __debug__ and sys.dont_write_bytecode
    assert sha256((D/'PLAN.md').read_bytes()).hexdigest()=='c94f41f6dec0c86ef183af9dfce53769642b352f090ea678a917117850120d7e'
    for path,h in PINS.items():assert sha256((ROOT/path).read_bytes()).hexdigest()==h
    data={r['member']:(r,k)for r,k in scan.selection()if r['group']!='BWV988'}
    assert len(data)==len({r['sha256']for r,k in data.values()})==157
    provenance={};seen={};counts={};sigs={};reports={}
    for i,((r,k),raw)in enumerate(sources.members(sources.MXL,data),1):
        assert sha256(raw).hexdigest()==r['sha256']
        fid=str(r['file'])
        assert fid not in provenance and '|BWV988'not in k
        notes,staff=read_mxl(raw,Counter());assert staff==2
        bars=ET.fromstring(sources.xml_bytes(raw)).findall('part/measure')
        forbidden={z for z,m in enumerate(bars,1) if any(n.findtext('staff')=='1' and
              n.find('notations/arpeggiate') is not None for n in m.findall('note'))}
        tally=Counter()
        entries=list(collect(notes,forbidden,tally))
        sigs[fid]=set(fingerprint(entries))
        counts[fid]=Counter(windows(entries,tally))
        assert counts[fid].total()==tally['n']
        reports[fid]=tally
        provenance[fid]=dict(group=k,member=r['member'],license=r['license'],url=r['url'],sha256=r['sha256'])
        if i%40==0:print(i,flush=True)
    assert len(provenance)==len(data)
    held=set().union(*(sigs[i]for i,r in provenance.items()if not r['group'].startswith('fit|')))
    groups=defaultdict(Counter);stats=defaultdict(Counter);dropped={}
    for f,r in provenance.items():
        k=r['group']
        overlap=sigs[f]&held if k.startswith('fit|')else set()
        if overlap:
            dropped[f]=dict(group=k,overlap=len(overlap))
            continue
        stats[k].update(reports[f]);stats[k]['editions']+=1
        groups[k].update(counts[f])
    raw=json.dumps(groups,sort_keys=True,separators=(',',':')).encode()
    L.mkdir(exist_ok=True,parents=True)
    (L/'counts.json.gz').write_bytes(gzip.compress(raw,mtime=0))
    result=dict(summary=dict(summary(stats)),dropped=dropped,credits=provenance,by_group=stats,
                code=sha256(Path(__file__).read_bytes()).hexdigest(),counts=sha256(raw).hexdigest(),pins=PINS)
    (D/'inventory.json').write_text(json.dumps(result,indent=1,sort_keys=True)+'\n')
    print('removed',dropped)
    for k,v in result['summary'].items():print(k,v)
if __name__=='__main__':main()
