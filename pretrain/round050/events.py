"""Counts only. Derive phase histograms from the pinned upper-staff editions."""
from pathlib import Path
from fractions import Fraction as F
from collections import Counter
import sys,json
from hashlib import sha256
from zipfile import ZipFile
from xml.etree import ElementTree as ET
D=Path(__file__).resolve().parent
R=D.parent/'round033'
sys.path.insert(0,str(R/'bass'))
import keyboard as base
from lower import partbars
src=base.extraction()
read=src.read
PINS='1397881ebe055f4d76bf86b7a7bf5e951e0a7d5cf3c01a8dbf86163facf9ebbb'

def tally(bars,meter):
    positions=[Counter() for i in range(3 if meter=='3/4' else 2)]
    width=F(3,len(positions))
    for sig,notes,broken,cut in bars:
        if broken or cut or sig!=meter:continue
        starts={a/width for a,b,m,fresh in notes if fresh}
        for i,counts in enumerate(positions):
            xs=sorted(t-i for t in starts if i<=t<i+1)
            if not xs or xs[0]!=0:continue
            counts['pulses']+=1
            if len(xs)==2:
                counts['two']+=1
                counts[str(xs[1])]+=1
            elif len(xs)>2:counts['more']+=1
    return positions

def extract():
    assert src.digest(R/'inventory.json')==PINS
    index=read(R/'inventory.json')['works']
    desired={k:v for k,v in index.items() if set(v['meters'])&{'3/4','6/8'}}
    credits={**src.ledger['credits'],**src.anonymous}
    extra=read(D/'sources/sources.json')['works']
    extra_keys={'897801','4555661','5637839','5078068','762891','160431'}
    for k in extra_keys:
        if k in credits:assert credits[k]['sha256']==extra[k]['sha256']
        else:credits[k]=extra[k]
    out={}
    def add(tag,bars,credit):
        meter='3/4' if credit['label'] in 'CP' else '6/8'
        counts=tally(bars,meter)
        total=sum(x['pulses'] for x in counts)
        if 'meters' in credit:
            assert total==credit['meters'][meter],tag
        if total:
            out[tag]=dict(credit,position=counts)
    mxls=set(desired)-set(src.sources.DCML)|extra_keys
    targets={credits[k]['mxl'].lstrip('./'):k for k in mxls}
    for k,payload in src.sources.members(src.sources.MXL,targets):
        credit=credits[k]
        assert not credit.get('conflict') and sha256(payload).hexdigest()==credit['sha256']
        assert credit['license'] in ('https://creativecommons.org/publicdomain/mark/1.0/','https://creativecommons.org/publicdomain/zero/1.0/')
        if k in extra_keys or k=='6283456':
            xml=ET.fromstring(src.sources.xml_bytes(payload))
            parts=xml.findall('part')
        if k in extra_keys:
            v=extra[k]
            no=v['part']
            a,b=v['bounds']
            assert xml.findall('part-list/score-part')[no-1].findtext('part-name')==v['instrument']
            bars=list(partbars(k,parts[no-1],1))[a:b]
            group='sensitivity' if v['role']=='sensitivity' else 'supplement'
            add(k+'-keys',bars,dict(v,partition=group))
        if k in desired:
            bars=partbars(k,parts[4],1) if k=='6283456' else src.prior.mxl(k,payload)
            add(k,bars,desired[k])
    assert src.digest(src.sources.COUPERIN)==src.prior.COUPERIN
    with ZipFile(src.sources.COUPERIN) as z:
        for k in set(desired)&set(src.sources.DCML):
            add(k,src.prior.dcml(z,k),desired[k])
    assert set(out)>=set(desired)
    out={k:{x:v for x,v in r.items() if x not in ('meters','counts','unique','pulses')} for k,r in sorted(out.items())}
    (D/'events.json').write_text(json.dumps(out,sort_keys=True,indent=1)+'\n')
    print(len(out))
if __name__=='__main__':extract()
