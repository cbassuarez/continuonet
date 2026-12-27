"""Derive per-anchor facts only, retaining no score excerpts or pitch sequences."""
from collections import Counter,defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from itertools import pairwise

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import survey
from catalog import bank,OUT,ROOT,PRE
import collect

TITLES=['sarabande','minuet']
CROPS={'BWV815':[(115,164),(209,242)],'BWV817':[(123,171),(261,309)]}
SELECTION={**survey.PAIRS,**{k:(v,v) for k,v in survey.COMPLETE.items()}}
LEDGERS=['pretrain/round026/banks/editions.json','local/round024/bank/index.json','local/work/signs20/summary.json',
         'pretrain/specials/left/sources.json','player/BAR-SPLITS.json','player/REENTRY-CREDITS.json',
         'player/ANSWER-CREDITS.json','player/PERIOD-CREDITS.json','pretrain/round025/dances/sources.json']


def metadata():
    rows=survey.pool(json.loads((OUT/'candidates.json').read_bytes()))
    for key,(a,b) in SELECTION.items():
        if key in CROPS:
            assert key[3:] in rows[a]['title']
        else:
            assert 'saraband' in rows[a]['title'].lower()
            assert re.search(r'menuet|minuett',rows[b]['title'],re.I)
    return rows


def audit():
    ids=set(k for group in SELECTION.values() for k in group)
    files={f:sha256((ROOT/f).read_bytes()).hexdigest() for f in LEDGERS}
    for f in LEDGERS:
        text=(ROOT/f).read_text()
        assert not any(re.search(r'(?<!\d)'+k+r'(?!\d)',text) for k in ids),f
    previous=json.loads((ROOT/LEDGERS[0]).read_bytes())
    examined=defaultdict(list)
    for row in previous:
        if row['group'] in SELECTION and re.search(r'sarabande|menuet|minuet',row['file'],re.I):
            assert row['split']!='train'
            examined[row['group']].append([row['file'],row['split']])
    prior=json.loads((PRE/'round025/dances/sources.json').read_bytes())
    trained=json.loads((PRE/'round025/dances/results.json').read_bytes())['training']
    works={prior['credits'][k]['groups'][1].lower() for k in trained}
    cached=set(json.loads((ROOT/'local/pretrain/round-010/data/pdmx-mid.json').read_bytes()))
    role={}
    for key,member in SELECTION.items():
        older=key.lower() if key.startswith('BWV') else key.replace('Corrette','suite')
        role[key]=dict(earlier_examined=examined[key],inventory_midi=sorted(set(member)&cached),
                       sibling_fitted=older in works)
    return dict(roles=role,ledger_hashes=files)


def anchor(notes,j,previous):
    starts=[(m,b) for a,b,m,new in notes if new and a==j]
    if not starts:
        return None
    held=any(b>j+1 for m,b in starts)
    fresh=any(j<a<=j+1 and new for a,b,m,new in notes)
    return [j,previous,int(len({m for m,b in starts})>1),int(held and not fresh),int(held)]


def stats(stream,crop):
    seen=Counter()
    prior=-1
    encoded=[]
    fingerprints=[]
    for i,(sig,notes,bad,cut) in enumerate(stream):
        if crop and not crop[0]<=i<crop[1]:
            continue
        if bad or sig!='3/4' or not notes:
            prior=-1
            seen[bad or ('meter' if sig!='3/4' else 'empty')]+=1
            fingerprints.append(None)
            continue
        floor=min(m for a,b,m,new in notes)
        signature=collect.h(sorted((a,b,m-floor,new) for a,b,m,new in notes))
        fingerprints.append(signature)
        rows=[q for j in (0,1) if (q:=anchor(notes,j,-1 if cut else prior)) is not None]
        encoded.append(dict(index=len(fingerprints)-1,signature=signature,rows=rows))
        strikes=len({a for a,b,m,new in notes if new})
        prior=-1 if cut else int(strikes>3)+int(strikes>6)
    return dict(eligible=len(encoded),excluded=seen,bars=encoded),fingerprints


def main():
    assert __debug__
    rows=metadata()
    provenance=audit()
    report={}
    credits={}
    grams=defaultdict(list)
    for k,raw in survey.verify(rows):
        header=survey.overview(k,raw)
        key,=set(key for key,pair in SELECTION.items() if k in pair)
        assert header['staves']==(['2'] if key.startswith('BWV') else [None,None])
        if key in CROPS:
            tags=dict(header['titles'])
            assert tags[CROPS[key][0][0]]=='Sarabande' and tags[CROPS[key][1][0]]=='Menuet'
        r=rows[k]
        credits[k]=dict(sha256=header['sha256'],suite=key,uri=r['credit_url'],license=r['license_url'],
                        title=r['title'],member=r['mxl'],parts=header['parts'],bars=header['bars'])
        for label,item in enumerate(SELECTION[key]):
            if item!=k:
                continue
            name=key+'/'+TITLES[label]
            assert name not in report
            crop=CROPS[key][label] if key in CROPS else None
            data,hashes=stats(collect.mxl(k,raw),crop)
            for i in range(len(hashes)-3):
                gram=hashes[i:i+4]
                if None not in gram:
                    grams[tuple(gram)].append((name,i))
            report[name]=dict(data,source=k,crop=crop)
    overlaps=Counter()
    removed=defaultdict(set)
    for matches in grams.values():
        for a,i in matches:
            for b,j in matches:
                if a<b:
                    overlaps[a+' vs '+b]+=1
                    removed[a].update(range(i,i+4))
                    removed[b].update(range(j,j+4))
    assert len(report)==2*len(SELECTION)
    for name,data in report.items():
        for bar in data['bars']:
            bar['cross']=bar['index'] in removed[name]
    bank.write(OUT/'anchors.json',report)
    bank.write(HERE/'sources.json',dict(provenance,archives=bank.PINS,credits=credits,cross=overlaps,
                crop=CROPS,pairs=SELECTION,anchors=sha256((OUT/'anchors.json').read_bytes()).hexdigest()))
    print('movements',len(report),'overlap matches',len(overlaps))


if __name__=='__main__':
    main()
