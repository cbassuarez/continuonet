"""Held-work test of written pulse placement at the same activity level."""
from collections import Counter, defaultdict
import csv
from fractions import Fraction
import gzip
from hashlib import sha256
import io
import json
from math import exp, log
from pathlib import Path
from statistics import mean
import sys
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0,str(HERE))
import pulse24

BARS = ROOT/'local/pretrain/round-011/data'
SCORES = ROOT/'local/work/grounds-written/couperin.zip'
COUPERIN = '7bdb16b42c0f9e13c4c484d1f930fe489c2021be7675a674da9ca0cae660724d'
C, P = 'chaconne','passacaille'
TRAIN = {'5377550':C, 'bwv582':P}
TEST = {'5368380':C, '5135608':P}
EXTERNAL = {'c03n08_chaconne_legere':C, 'c13n04_chaconne':C}


def digest(path):
    with path.open('rb') as f:
        d = sha256()
        for chunk in iter(lambda: f.read(1<<18),b''):
            d.update(chunk)
        return d.hexdigest()


def archives():
    pins = json.loads((ROOT/'pretrain/bars/inputs.json').read_bytes())['sha256']
    groups = defaultdict(list)
    excluded = Counter()
    sources = {}
    for split,keys in [('train',TRAIN),('dev',{'5912365':P}),('test',TEST)]:
        file = BARS/(split+'-bars.json.gz')
        sources[split] = digest(file)
        assert sources[split]==pins['data/'+file.name]
        with gzip.open(file) as f:
            for row in json.load(f):
                key = row['id']
                if key not in keys:
                    continue
                assert row['role']=='key'
                if not row['count']:
                    excluded[key+' copy']+=1
                elif split=='dev':
                    assert len(row['shape'])==4
                    excluded[key+' 4/4']+=1
                else:
                    assert len(row['shape'])==3
                    groups[key].append(tuple(row['shape']))
    # Separate edition. Recover bar masks from exact upper-staff onsets.
    sources['external'] = digest(SCORES)
    assert sources['external']==COUPERIN
    with ZipFile(SCORES) as z:
        def read(suffix):
            name, = [n for n in z.namelist() if n.endswith('/'+suffix+'.tsv')]
            with z.open(name) as f:
                yield from csv.DictReader(io.TextIOWrapper(f),delimiter='\t')
        for work in EXTERNAL:
            bars = {}
            for r in read(work+'.measures'):
                assert r['timesig']=='3/8'
                if (Fraction(r['act_dur'])==Fraction(3,8) and Fraction(r['mc_offset'])==0
                    and r['quarterbeats'] and not r['repeats'] and ',' not in r['next']):
                    bars[r['mc']] = [0,0,0]
                else:
                    excluded[work+' partial or boundary']+=1
            for r in read(work+'.notes'):
                if r['staff']!='1' or r['mc'] not in bars or r['gracenote']:
                    continue
                assert r['tied'] in ('','1','0','-1')
                if r['tied'] in ('0','-1'):
                    continue
                onset = Fraction(r['mc_onset'])*8
                assert 0<=onset<3
                b = bars[r['mc']]
                if (4*onset).denominator!=1:
                    b[int(onset)]=16
                elif b[int(onset)]!=16:
                    b[int(onset)] |= 1<<(int(4*onset)%4)
            groups[work].extend(map(tuple,bars.values()))
    assert set(groups)==set(TRAIN)|set(TEST)|set(EXTERNAL)
    return groups,excluded,sources


def census(bars,kind,unique=False):
    counts={'1':[0]*3,'2':[0]*3}
    other = no_contrast = 0
    shapes = sorted(set(bars)) if unique else bars
    for bar in shapes:
        if 16 in bar:
            other+=1
            continue
        x = [bool(m & (1 if kind=='pulse' else 14)) for m in bar]
        target=pulse24.exception(x)
        if target:
            k,index=target
            counts[k][index]+=1
        else:
            no_contrast+=1
    n = sum(map(sum,counts.values()))
    assert len(shapes)==n+other+no_contrast
    return dict(n=n,other=other,constant=no_contrast,bars=len(shapes),counts=counts)


def estimate(stats):
    return {k:[(x+2)/(sum(v)+6) for x in v] for k,v in stats['counts'].items()}


def evaluate(stats,model,name):
    if not stats['n']:
        return
    rival=P if name==C else C
    score=Counter()
    for k,counts in stats['counts'].items():
        a,b = model[name][k],model[rival][k]
        for j,n in enumerate(counts):
            for key,p in dict(title=a[j],other=b[j],pooled=(a[j]+b[j])/2,
                              flat=1/3,rotate1=a[j-1],rotate2=a[j-2]).items():
                score[key] -= n*log(p)/stats['n']
    return dict(score)


def assessment(data,kind,unique):
    counts={name:census(bars,kind,unique) for name,bars in data.items()}
    tables={genre:estimate(counts[work]) for work,genre in TRAIN.items()}
    losses={work:evaluate(counts[work],tables,genre) for work,genre in {**TEST,**EXTERNAL}.items()}
    common=[losses[k] for k in TEST if losses[k]]
    avg = {k:mean(r[k] for r in common) for k in common[0]} if common else {}
    gate = (all(v and v['title']<min(v['other'],v['pooled']) for v in losses.values())
            and len(common)==2 and avg['title']<min(avg[k] for k in ('flat','rotate1','rotate2')))
    return dict(counts=counts, tables=tables, losses=losses, held_mean=avg, gate=bool(gate))


def main():
    if not __debug__:
        raise SystemExit('Enable assertions')
    data,excluded,sources=archives()
    results = {name:{kind:assessment(data,kind,unique) for kind in ('pulse','inside')}
               for name,unique in [('primary',False),('unique',True)]}
    tables = {tag:{kind:r['tables'][tag] for kind,r in results['primary'].items()} for tag in (C,P)}
    for k in ('pulse','inside'):
        for bits in [(0,1,0),(1,1,0)]:
            vals = [pulse24.preference(tables,style,k,bits) for style in (C,P)]
            assert abs(sum(exp(v) for v in vals)-2)<1e-9
        assert pulse24.preference(tables,'sicilienne',k,(1,0,1)) is None
        assert pulse24.preference(tables,P,k,(1,1,1)) is None
        for name in ('primary','unique'):
            r=results[name][k]
            print(k,name,r['held_mean'],'passed',r['gate'])
    info=dict(train=TRAIN,test=TEST,external=EXTERNAL,hashes=sources,exclusions=excluded,
              additional_independent_works=0,automatic=False,results=results)
    for path,value in (('pulse.json',info),('tables.json',tables)):
        (HERE/path).write_text(json.dumps(value,allow_nan=False,indent=2)+'\n')


if __name__=='__main__':
    main()
