"""Read only licensed metadata and approved PDMX MusicXML members, in memory."""
from collections import Counter
import csv
import hashlib
import gzip
from io import BytesIO
import json
from pathlib import Path
import re
import resource
import sys
import tarfile
import xml.etree.ElementTree as ET
import zipfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OUT=ROOT/'local/round025/dances'
SRC=ROOT/'local/pretrain/round-010/sources'
MXL=ROOT/'local/pretrain/round-011/sources/mxl.tar.gz'
COUPERIN=ROOT/'local/work/grounds-written/couperin.zip'
PINS={'PDMX.csv':'30392ccf38bb63ce70e7afae70f9c88c','metadata.tar.gz':'5bc79445090dd2fe5e96cffa77a3461c',
      'mxl.tar.gz':'49ffd75ecf5489c0be6d41182eb11ff7'}
TAGS={'C':r'\b(?:cha[ck]{1,2}[oa]n|[cz]iac{1,2}h?on|ch[ae]con|ciac{1,2}on)',
      'P':r'\b(?:pas{1,2}a[ckg]+[ah]|pas{1,2}ac[ck]|pas{1,2}eg[ag])',
      'S':r'\b(?:sici[lg]|sicilli|sicyl[ia]|secilia)'}
NAMES={k:re.compile(v,re.I) for k,v in TAGS.items()}


# Work IDs group editions. A catalog designation alone is insufficient.
# Canonical sources chosen before measuring any statistical outcome.
PRIMARY={
 '5476201':('corrette','suite2','C','line','fr'),
 '5368380':('buxtehude','buxwv159','C','keyboard','es'),
 '5374300':('handel','hwv485','C','line','de'),
 '5078068':('handel','terpsichore','C','line','en'),
 '5601664':('lully','scaramouches','C','keyboard','fr'),
 '5831598':('pez','chaconne-d','C','line','nl'),
 '5377550':('pachelbel','p43','C','keyboard','en'),
 '5637839':('marais','chacone','C','line','fr'),
 '41569':('weiss','ciacona','C','plucked','it'),
 '96549':('biber','presentation','C','line','en'),
 '5135608':('buxtehude','buxwv161','P','keyboard','en'),
 '5912365':('handel','hwv432','P','keyboard','fr'),
 '4820047':('bach','bwv582','P','keyboard','en'),
 '6283456':('lully','lwv73','P','vocal','fr'),
 '6120398':('visee','livre1682','P','plucked','fr'),
 '5003960':('vivaldi','op3n11','S','line','en'),
 '4555661':('bach','bwv1031','S','line','de'),
 '4575450':('purcell','siciliano','S','line','it'),
 '5746191':('stefani','ingrata','A','vocal','it'),
 '5752418':('stefani','ardu','A','vocal','it')}
# Compare gigues by composer or the same written meter. No expansions of
# other instrumentations or recordings of these individual movements.
CONTROLS={
 **{str(i):('bach','bwv'+str(b),'G','keyboard','en') for i,b in (
     (130367,806),(130380,807),(130386,808),(130392,809),(130426,811),(130147,812),
     (130158,813),(130180,814),(130203,816),(130215,817),(130604,827),(130620,828),
     (130627,829),(130554,825))},
 '6362617':('vivaldi','rv27','G','line','it'),
 '5032801':('purcell','jigg','G','line','en'),
 '5917090':('handel','hwv432-gigue','G','keyboard','de'),
 '5419742':('corelli','gigue','G','line','fr')}
SELECTED={**PRIMARY,**CONTROLS}
ALTERNATES={'5831592':'5831598','5699070':'5368380','5819847':'4820047','5609974':'4555661'}
EXCLUDE={
 '5954695':'conflicting XML Courante and caption chaconne',
 '5668511':'conflicting sonata and key in XML header',
 '4185416':'conflicting aria and title',
 '32540':'opening meter missing in written source',
 '5912290':'ambiguous work and instrument attribution',
 '4995950':'anonymous passacalle, origin unclear',
 '4567575':'anonymous title and uncertain context',
 '41661':'altered edition of Weiss group',
 '4555776':'additional BWV 1031 arrangement','5867090':'additional BWV 1031 arrangement',
 '165281':'additional BWV 582 arrangement','5622092':'additional BWV 582 arrangement',
 '495426':'additional BWV 582 arrangement'}
DCML={
 'c03n08_chaconne_legere':'C','c13n04_chaconne':'C',
 'c06n05_siciliene':'S','c07n06_siciliene':'S',
 'c01n05_gigue':'G','c11n07_gigue':'G',
 'c01n03_sarabande':'control','c03n04_sarabande_grave':'control',
 'c04n05_sarabande':'control','c05n03_sarabande':'control','c06n03_sarabande':'control',
 'c07n03_sarabande':'control','c09n06_Sarabande':'control','c13n03_sarabande':'control',
 'c14n03_sarabande':'control'}


def write(path,value):
    path.write_text(json.dumps(value,sort_keys=True,indent=2,ensure_ascii=False,allow_nan=False)+'\n')


def verify(path):
    with path.open('rb') as f:
        if hashlib.file_digest(f,'md5').hexdigest()!=PINS[path.name]:
            raise ValueError('Unexpected local Zenodo edition',path)


def catalog():
    path=SRC/'PDMX.csv'
    verify(path)
    csv.field_size_limit(2**24)
    rows={}
    seen=Counter()
    with path.open() as f:
        for row in csv.DictReader(f):
            seen['rows']+=1
            text=' '.join(row[k] for k in ('title','song_name','subtitle'))
            names=[k for k,v in NAMES.items() if v.search(text)]
            key=Path(row['metadata']).stem
            if not names and key in CONTROLS:
                names=['G']
                seen['selected_gigues']+=1
            if not names:
                continue
            if names!=['G']:
                seen['matches']+=1
            if row['license_conflict']!='False':
                seen['license_conflict']+=1
            elif row['license'] not in ('cc-zero','publicdomain'):
                seen['other_terms']+=1
            elif row['metadata']=='NA' or row['mxl']=='NA':
                seen['missing']+=1
            else:
                key=Path(row['metadata']).stem
                assert key not in rows
                rows[key]=dict(row,labels=names)
    return rows,seen


def members(path,targets):
    verify(path)
    found=set()
    with gzip.open(path,'rb') as archive, tarfile.open(fileobj=archive,mode='r|',bufsize=65536,stream=True) as tar:
        for m in tar:
            name=m.name.lstrip('./')
            if name not in targets:
                continue
            if not m.isfile() or m.size>8_000_000 or name in found:
                raise ValueError('Unexpected archive member',name)
            found.add(name)
            yield targets[name],tar.extractfile(m).read()
    assert found==set(targets),set(targets)-found


def xml_bytes(data):
    with zipfile.ZipFile(BytesIO(data)) as z:
        name,=[v for v in z.infolist() if v.filename.endswith(('.xml','.musicxml'))
               and '/' not in v.filename and v.file_size<8_000_000]
        raw=z.read(name)
    if b'<!ENTITY' in raw.upper():
        raise ValueError('Unexpected entity')
    return raw


def survey(rows,keys):
    info={}
    for k,raw in members(MXL,{rows[k]['mxl'].lstrip('./'):k for k in keys}):
        x=ET.fromstring(xml_bytes(raw))
        parts=[p.findtext('part-name') for p in x.findall('part-list/score-part')]
        ms=x.findall('part')[0].findall('measure')
        times=[(i,t.findtext('beats'),t.findtext('beat-type')) for i,m in enumerate(ms) for t in m.iter('time')]
        info[k]=dict(parts=parts,bars=len(ms),meters=times,sha256=hashlib.sha256(raw).hexdigest(),
                     staves=[p.findtext('measure/attributes/staves') for p in x.findall('part')],
                     first=x.findtext('work/work-title'),id=x.tag)
    write(OUT/'survey.json',info)


def usage():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/(1048576 if sys.platform=='darwin' else 1024)


if __name__=='__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    rows,seen=catalog()
    write(OUT/'catalog.json',rows)
    print(seen,len(rows),flush=True)
    if len(sys.argv)>1:
        survey(rows,sys.argv[1:])
    print('MiB',usage())
