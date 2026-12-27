"""Check the local title metadata and verify grouped tests from scalar counts."""
import sys,io,csv,re,json,zipfile,math
from pathlib import Path
from collections import Counter,defaultdict
from statistics import mean
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import score,observe
ROOT=D.parents[2]
from hashlib import sha256

def inventory():
    series=ROOT/'local/pretrain'
    names=[(6,n) for n in ('corelli','bach_en_fr_suites','sweelinck_keyboard','kleine_geistliche_konzerte')]
    names.extend((9,n) for n in ('couperin_clavecin','handel_keyboard','scarlatti_sonatas',
                                'cpe_bach_keyboard','peri_euridice','pergolesi_stabat_mater'))
    paths=[series/f'round-{n:03d}/sources/{name}.zip' for n,name in names]
    paths.append(ROOT/'local/work/grounds-written/couperin.zip')
    out={}
    for path in paths:
        with zipfile.ZipFile(path) as z:
            file,=[n for n in z.namelist() if n.endswith('/metadata.tsv')]
            raw=z.read(file)
        rows=list(csv.DictReader(io.StringIO(raw.decode()),delimiter='\t'))
        matches={}
        for row in rows:
            if any(re.search(r'(?:chac|ciac|sic[iy]l|passa|gigue|giga|jigg)',str(v),re.I) for v in row.values()):
                matches[next(iter(row.values()))]=row.get('TimeSig')
        out[path.name]=dict(records=len(rows),matches=matches,sha256=sha256(raw).hexdigest())
    return out

def tests():
    from fractions import Fraction as F
    # Isolated artificial boundaries test the representation only.
    info=dict(work='unit',composer='unknown',role='unit',label='unit',meter='3/4')
    def bar(shift=0):
        return ('3/4',[(F(i),F(i+1),m+shift,True) for i,m in enumerate((60,62,65))],None,False)
    a=bar()
    stop=(a[0],a[1],None,True)
    bad=(a[0],a[1],'bad',False)
    tied=('3/4',[(0,2,65,False),(2,3,66,True)],None,False)
    count=observe.observe(info,[a,stop,bar(5),bad,tied])['summary']
    assert count['total']==4 and count['near']==2 and count['unique']==2
    assert count['continuing']==2 and count['top_fresh']==7
    assert observe.observe(info,[a,a])['summary']['total']==5
    for label,group in [('CP',score.CP),('SG',score.SG)]:
        for k in group:
            for row in score.WORK[k]['cells']:
                a,b,c,d,n,y,m,v=row
                assert 0<m<=n and 0<=v<=y<=n and 0<=m-v<=n-y
    for name,digest in score.DOC['pins'].items():assert sha256((D/name).read_bytes()).hexdigest()==digest
    doc=json.loads((D/'results.json').read_bytes())
    for name,digest in doc['pins'].items():assert sha256((D/name).read_bytes()).hexdigest()==digest
    assert len(doc['swaps'])==10 and len({tuple(s['assigned_P']) for s in doc['swaps']})==10
    assert doc['CP']['role']['composers']=={} and 'S' not in doc['SG']['role']['by_label']

def equal_composer(names,whole):
    """Additional sensitivity after observing the primary result. Ignore titles in training.
    Keep the primary test cells fixed and give equal weight to training composers."""
    cells=score.bank(names,'full')
    by_label=defaultdict(list)
    for k in names:
        totals=Counter()
        for context,(n,y) in cells[k].items():
            sample=defaultdict(list)
            train_labels=set()
            for j in names:
                if j==k or (whole and score.INFO[j]['composer']==score.INFO[k]['composer']):continue
                if context in cells[j]:
                    count,hit=cells[j][context]
                    sample[score.INFO[j]['composer']].append(hit/count)
                    train_labels.add(score.LABEL[j])
            if len(train_labels)<2:continue
            p=(4*mean(mean(v) for v in sample.values())+.5)/5
            totals['loss']+=-math.log(p)*y-math.log1p(-p)*(n-y)
            totals['brier']+=(p-1)**2*y+p*p*(n-y)
            totals['n']+=n
        by_label[score.LABEL[k]].append({f:totals[f]/totals['n'] for f in ('loss','brier')})
    return score.average(score.average(z) for z in by_label.values())

if __name__=='__main__':
    tests()
    data=dict(metadata=inventory(),equal_composer=dict(CP=equal_composer(score.CP,True),SG=equal_composer(score.SG,False)))
    (D/'audit.json').write_text(json.dumps(data,indent=1,sort_keys=True)+'\n')
    print(sum(r['records'] for r in data['metadata'].values()),sum(len(r['matches']) for r in data['metadata'].values()),data['equal_composer'])
