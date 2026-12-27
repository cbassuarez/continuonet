"""Read screened keyboard editions. Store only onset positions in the local study."""
from collections import Counter
from pathlib import Path
from hashlib import sha256
import gzip, json, sys
D=Path(__file__).resolve().parent
ROOT=D.parents[2]
L=ROOT/'local/round056/pulse'
sys.path.insert(0,str(ROOT))
from pretrain.round054.rhythm.scan import selection,sources
from pretrain.round025.dances.collect import mxl
def collect():
    L.mkdir(parents=True,exist_ok=True)
    files={r['member']:(r,g) for r,g in selection()}
    catalog={}; sequences={}; bad={}
    for (r,g),data in sources.members(sources.MXL,files):
        k=r['file']
        assert k not in catalog and sha256(data).hexdigest()==r['sha256']
        skips=Counter(); bars=[]; counts=Counter(); prev=None
        try:
            for sig,notes,fault,boundary in mxl(k,data):
                if fault or boundary or sig not in ('3/4','6/8','9/8','12/8','2/4','4/4'):
                    skips[fault or ('boundary' if boundary else str(sig))]+=1
                    prev=None
                    continue
                starts={t*960 for t,u,m,fresh in notes if fresh and u>t}
                if any(t.denominator!=1 or t<0 for t in starts):
                    skips['off_grid']+=1
                    prev=None
                    continue
                if prev!=sig: bars.append([sig,[]])
                bars[-1][1].append(sorted(map(int,starts)))
                counts[sig]+=1
                prev=sig
        except (AssertionError,ValueError,TypeError,ZeroDivisionError) as exc:
            bad[k]=type(exc).__name__
            continue
        catalog[k]=dict(group=g,bars=counts,excluded=skips,sha256=r['sha256'],license=r['license'],member=r['member'])
        if bars:sequences[k]=bars
    raw=json.dumps(sequences,separators=(',',':'),sort_keys=True).encode()
    (L/'onsets.json.gz').write_bytes(gzip.compress(raw,mtime=0))
    inventory=dict(files=catalog,errors=bad,rows=sha256(raw).hexdigest(),source=sha256(Path(__file__).read_bytes()).hexdigest())
    (D/'inventory.json').write_text(json.dumps(inventory,sort_keys=True,indent=1)+'\n')
    print('files',len(catalog),bad)
    for sig in ('2/4','3/4','4/4','6/8','9/8','12/8'):
        for split in ('fit','test','external'):
            m=[r for r in catalog.values() if r['group'].startswith(split+'|') and r['bars'][sig]]
            print(sig,split,len(m),len(set(r['group'] for r in m)),sum(r['bars'][sig] for r in m))
if __name__=='__main__':collect()
