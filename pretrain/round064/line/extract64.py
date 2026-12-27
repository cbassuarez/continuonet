"""Group counts of relative motion. Use the existing screened score bank only."""
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import gzip,json,sys,xml.etree.ElementTree as ET
D=Path(__file__).resolve().parent
PRE=D.parents[1]
ROOT=PRE.parent
L=ROOT/'local/round064/line'
def sha(p):return sha256(p.read_bytes()).hexdigest()
def pinned(p,h):
    assert sha(p)==h,p
    return p
plan=pinned(D/'PLAN.md','cf34243967ee57fd5009582ed41a5aba7e2ec9f56ad55631a7b2542e16c9a85f')
before=PRE/'round062/written'
pinned(before/'extract.py','328f5d9428dbaf9fe1ec101139c49ccedd4f0567bb557706885524c2625134e9')
bank=pinned(before/'inventory.json','f944fa429a037181f8d35111d798ae9df769eb9966a985ad05ed38f9f8a73938')
sys.path.insert(0,str(ROOT))
from pretrain.round062.written import extract as prev
TRIADS={frozenset((i,(i+c)%12,(i+g)%12)) for i in range(12) for c,g in [(3,7),(4,7),(3,6)]}
def turn(x,y):
    return 0 if x*y>0 else 1 if x==-y else 2
def labels(x,y,fast):
    a,b=x[-2:]
    pcs=frozenset([0,a%12,(a+b)%12])
    yield 'all'
    if len(x)>=3 and sum(abs(i)>=3 for i in x[-3:])>=2:yield 'skips'
    if pcs in TRIADS and (a+b+y)%12 in pcs:yield 'triad'
    if fast:yield 'fast'
    if len(x)>=8:yield 'eight'
def events(entries):
    prior=None
    history=[]
    gap=None
    for now in entries:
        if prior and prior['size']==now['size']==1 and prev.connected(prior,now) and 0<abs(now['top']-prior['top'])<=9:
            step=now['t']-prior['t']
            if step!=gap:history=[]
            gap=step
            y=now['top']-prior['top']
            if len(history)>=2:yield tuple(history),y,int(gap.denominator>=4)
            history=(history+[y])[-8:]
        else:
            history=[]
            gap=None
        prior=now
def inventory():
    for path,h in prev.PINS.items():pinned(ROOT/path,h)
    prior=json.loads(bank.read_bytes())
    data={r['member']:(r,k) for r,k in prev.scan.selection()if r['group']!='BWV988'}
    assert len(data)==157 and len(prior['dropped'])==4
    counts=defaultdict(Counter)
    groups=defaultdict(Counter)
    seen=set()
    for (r,k),raw in prev.sources.members(prev.sources.MXL,data):
        fid=str(r['file'])
        credit=prior['credits'][fid]
        assert fid not in seen and credit['group']==k and 'BWV988'not in k
        assert credit['license'] in {'cc-zero','publicdomain'} and credit['sha256']==sha256(raw).hexdigest()
        seen.add(fid)
        if fid in prior['dropped']:continue
        notes,staff=prev.read_mxl(raw,Counter());assert staff==2
        bars=ET.fromstring(prev.sources.xml_bytes(raw)).findall('part/measure')
        bad={z for z,m in enumerate(bars,1) if any(n.findtext('staff')=='1' and
              n.find('notations/arpeggiate') is not None for n in m.findall('note'))}
        tally=Counter()
        for x,y,fast in events(prev.collect(notes,bad,tally)):
            code=','.join(map(str,(*x,y,fast)))
            counts[k][code]+=1
            for tag in labels(x,y,fast):
                groups[k][tag]+=1
                groups[k][tag+'-'+str(turn(x[-1],y))]+=1
        groups[k]['editions']+=1
        groups[k]['usable']+=tally['ok']
        if len(seen)%40==0:print(len(seen),flush=True)
    assert seen==set(prior['credits']) and set(groups)==set(prior['by_group'])
    table={}
    for part in ('fit','test','external'):
        subset=[v for k,v in groups.items()if k.startswith(part+'|')]
        total=sum(subset,Counter())
        table[part]={}
        for tag in ('all','skips','triad','fast','eight'):
            n=total[tag]
            table[part][tag]=dict(n=n,groups=sum(bool(r[tag])for r in subset),
                largest=max(r[tag]for r in subset),targets=[total[tag+'-'+str(j)]for j in range(3)])
            assert n==sum(table[part][tag]['targets'])
        print(part,table[part],flush=True)
    raw=json.dumps(counts,sort_keys=True,separators=(',',':')).encode()
    L.mkdir(parents=True,exist_ok=True)
    (L/'counts.json.gz').write_bytes(gzip.compress(raw,mtime=0))
    out=dict(method=sha(Path(__file__)),plan=sha(plan),inventory=sha(bank),editions=len(seen)-len(prior['dropped']),
             counts=sha256(raw).hexdigest(),summary=table,groups=groups)
    (D/'inventory.json').write_text(json.dumps(out,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':inventory()
