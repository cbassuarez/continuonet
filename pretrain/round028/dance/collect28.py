"""Read pinned public-domain editions, persist local measurements without absolute pitches."""
from collections import Counter
from fractions import Fraction as Q
from hashlib import sha256
from io import BytesIO
from zipfile import ZipFile
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as ET

HERE=Path(__file__).resolve().parent
PRE=HERE.parents[1]
ROOT=PRE.parent
OUT=ROOT/'local/round028/dance'
sys.path.insert(0,str(PRE/'round025/dances'))
import collect,sources
LEDGER=json.loads((PRE/'round025/dances/sources.json').read_bytes())
TRAIN=json.loads((PRE/'round025/dances/results.json').read_bytes())['training']
CREDITS={k:v for k,v in LEDGER['credits'].items() if k in TRAIN and set(v['meters'])&{'3/4','3/2','4/4','6/8','12/8'}}
CREDITS.update({k:dict(v,groups=['anonymous',v['title'],'S','line','de'])
                for k,v in json.loads((PRE/'round027/styles/siciliano.json').read_bytes())['credits'].items()})


def h(x):
    return collect.h(x)[:18]


def describe(sig,notes,reason,cut):
    if reason:
        return [sig,reason]
    _,npulses,unit,compound=collect.head.meter(sig)
    unit=4*Q(sig)/npulses
    new=[(a,b,m) for a,b,m,w in notes if w]
    starts=sorted({a for a,b,m in new})
    down=sorted({m for a,b,m in new if a==0})
    sounding=sorted({m for a,b,m,t in notes if a==0})
    mask=[[(a-j*unit)/unit for a in starts if unit*j<=a<unit*(j+1)] for j in range(npulses)]
    def attack(v):
        if set(v)==collect.TERNARY[1]:return 'd'
        if set(v)==collect.TERNARY[0]:return 'e'
        if set(v)=={0}:return 's'
        if set(v)=={0,Q(1,2)}:return 'p'
        return 'x' if v else '-'
    reg=sorted(m for a,b,m in new)
    return dict(sig=sig,cut=cut,shape=h(starts),count=len(starts),
                poly=sum(1 for a,b,m in new if a==0),legato=bool(sounding),
                low=h(down[0]%12) if down else None,exactlow=h(down[0]) if down else None,
                top=h(down[-1]) if down else None,
                high=h(max(reg)) if reg else None,
                center=round(sum(reg)/len(reg)) if reg else None,
                group=''.join(attack(v) for v in mask),pulse=[len(v) for v in mask],
                edge=[int(0 in v) for v in mask])


def staff(k,part,j):
    # First staff + first part is the original R025 extraction. For other
    # staves, retain all timing but exchange their staff labels before parsing.
    for n in part.iter('note'):
        el=n.find('staff')
        if el is None:
            if j==1:continue
            el=ET.SubElement(n,'staff')
            el.text='1'
        if j!=1:
            if el.text=='1':el.text=str(j)
            elif el.text==str(j):el.text='1'
    raw=ET.tostring(part)
    data=BytesIO()
    with ZipFile(data,'w') as z:
        z.writestr('part.xml',raw)
    return [describe(*v) for v in collect.mxl(k,data.getvalue())]


def main():
    assert __debug__
    data={}
    for k,info in CREDITS.items():
        assert not info.get('conflict') and info['license'] in ('https://creativecommons.org/publicdomain/zero/1.0/','https://creativecommons.org/publicdomain/mark/1.0/')
    for k,payload in sources.members(sources.MXL,{v['mxl'].lstrip('./'):k for k,v in CREDITS.items()}):
        info=CREDITS[k]
        assert sha256(payload).hexdigest()==info['sha256']
        xml=ET.fromstring(sources.xml_bytes(payload))
        names=[p.findtext('part-name') for p in xml.findall('part-list/score-part')]
        allparts=xml.findall('part')
        selected=sorted({0,len(allparts)-1})
        measures={}
        for i in selected:
            p=allparts[i]
            total=max([int(n.text) for n in p.findall('measure/attributes/staves')]+[1])
            for j in sorted({1,total}):
                rows=staff(k,p,j)
                measures[f'{i+1}.{j}']=rows
                if i==0 and j==1 and k in TRAIN:
                    assert Counter(v['sig'] for v in rows if isinstance(v,dict))==info['meters'],k
        data[k]=dict(names=names,measures=measures)
        print(k,names,list(measures),flush=True)
    sources.write(OUT/'features.json',data)
    print('MiB',sources.usage())


if __name__=='__main__':
    OUT.mkdir(exist_ok=True,parents=True)
    main()
