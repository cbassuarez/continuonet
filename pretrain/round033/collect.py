"""Recover exact rhythm fractions from screened local editions. No pitch sequences retained."""
from collections import Counter
from fractions import Fraction as Q
from pathlib import Path
from hashlib import sha256
import gzip,json,sys
import xml.etree.ElementTree as ET
from zipfile import ZipFile
HERE=Path(__file__).resolve().parent
PRE=HERE.parent
ROOT=PRE.parent
LOCAL=ROOT/'local/round033'
sys.path.insert(0,str(PRE/'round025/dances'))
import collect as prior
import sources
read=lambda f:json.loads(f.read_bytes())
digest=lambda f:sha256(f.read_bytes()).hexdigest()
ledger=read(PRE/'round025/dances/sources.json')
anonymous=read(PRE/'round027/styles/siciliano.json')['credits']
selected={'3/4':'CP','6/8':'SG','12/8':'SG'}
def eligible(v):
    return any(k in v['meters'] and v['groups'][2] in tags for k,tags in selected.items())

def rows(bars):
    previous=None
    last=None
    seen=set()
    for sig,notes,broken,cut in bars:
        if broken or cut or sig not in selected:
            previous=last=None
            continue
        if sig!=last:previous=None
        last=sig
        n=prior.head.meter(sig)[1]
        width=Q(4)*Q(sig)/n
        starts={a/width for a,b,m,fresh in notes if fresh}
        assert all(0<=t<n for t in starts)
        for j in range(n):
            local=tuple(sorted(t-j for t in starts if j<=t<j+1))
            if local and local[0]==0:
                pattern=(sig,j,previous,local)
                y=0 if len(local)==1 else 1 if local[1]<Q(1,2) else 2 if local[1]==Q(1,2) else 3
                yield [sig,j,-1 if previous is None else min(3,len(previous)),y,int(len(local)>2),
                       int(pattern not in seen)]
                seen.add(pattern)
            previous=local

def main():
    for line in (HERE/'inputs.sha256').read_text().splitlines():
        v,path=line.split('  ')
        assert digest(ROOT/path)==v
    out={}
    catalog={}
    credits={k:v for k,v in ledger['credits'].items() if k in sources.SELECTED and eligible(v)}
    credits.update({k:dict(v,groups=['anonymous',v['title'],'S','line','de']) for k,v in anonymous.items()})
    def insert(k,bars):
        v=credits[k]
        name,title,label,role,*_=v['groups']
        if k=='6283456':role='keyboard'
        data=list(rows(bars))
        if not data:return
        if name in ('anonymous','couperin'):partition='external'
        elif label in 'CP' and role!='keyboard':partition='other'
        else:partition='fit'
        out[k]=data
        catalog[k]=dict(composer=name,title=title,label=label,role=role,partition=partition,sha256=v['sha256'],
            pulses=len(data),unique=sum(v[-1] for v in data),counts=Counter(str(v[3]) for v in data),
            meters=Counter(v[0] for v in data))
    for k,payload in sources.members(sources.MXL,{v['mxl'].lstrip('./'):k for k,v in credits.items()}):
        v=credits[k]
        assert sha256(payload).hexdigest()==v['sha256'] and not v.get('conflict')
        assert v['license'] in ('https://creativecommons.org/publicdomain/mark/1.0/','https://creativecommons.org/publicdomain/zero/1.0/')
        if k=='6283456':
            xml=ET.fromstring(sources.xml_bytes(payload))
            part=xml.findall('part')[4]
            assert 'piano' in xml.findall('part-list/score-part')[4].findtext('part-name').lower()
            stream=prior.BytesIO()
            with ZipFile(stream,'w') as z:z.writestr('part.xml',ET.tostring(part))
            payload=stream.getvalue()
        insert(k,prior.mxl(k,payload))
    assert all(k in out for k in credits)
    assert digest(sources.COUPERIN)==prior.COUPERIN
    with ZipFile(sources.COUPERIN) as z:
        for k in sources.DCML:
            v=ledger['credits'][k]
            if eligible(v):
                credits[k]=v
                insert(k,prior.dcml(z,k))
    text=json.dumps(out,sort_keys=True,separators=(',',':')).encode()
    LOCAL.mkdir(parents=True,exist_ok=True)
    (LOCAL/'pulses.json.gz').write_bytes(gzip.compress(text,mtime=0))
    summary=dict(pins=digest(HERE/'inputs.sha256'),code=digest(HERE/'collect.py'),sha256=sha256(text).hexdigest(),
                 works=catalog,totals={})
    for group in ('fit','external','other'):
        tally=summary['totals'][group]={}
        for label in 'CPSG':
            v=[c for c in catalog.values() if c['partition']==group and c['label']==label]
            tally[label]=dict(files=len(v),composers=len(set(r['composer'] for r in v)),
                pulses=sum(r['pulses'] for r in v),unique=sum(r['unique'] for r in v))
    print(summary['totals'])
    (HERE/'inventory.json').write_text(json.dumps(summary,indent=1,sort_keys=True)+'\n')
if __name__=='__main__':main()
