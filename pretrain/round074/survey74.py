"""One pass over the existing licensed metadata and XML, retaining no note sequences."""
from pathlib import Path
import sys,json,re,hashlib,zipfile,xml.etree.ElementTree as ET
from collections import Counter
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from catalog74 import (normalize,src,OUT,digest,compact,fetch,save,PAT,CAT,DANCE)
def roster():
    table=OUT/'table.json.gz'
    assert digest(table)==json.loads((D/'table.json').read_bytes())['records']
    return fetch(table)
def prepare(rows):
    path=OUT/'provenance.json.gz'
    if path.exists():
        data=fetch(path)
        assert set(rows)==set(data)
        return data
    credits={}
    names={r['metadata'].lstrip('./'):k for k,r in rows.items()}
    assert len(names)==len(rows)
    for k,raw in src.members(src.SRC/'metadata.tar.gz',names):
        try:
            info=json.loads(raw)['data']['score']
            assert info['license']==rows[k]['license']
            assert info['url'].split('/')[-1]==k and info['url'].startswith('https://musescore.com/')
            credits[k]=dict(license=info['license'],url=info['url'],hash=hashlib.sha256(raw).hexdigest())
        except (KeyError,AssertionError,TypeError,ValueError)as exc:
            credits[k]=dict(drop=type(exc).__name__)
        if len(credits)%1000==0:print('credits',len(credits),flush=True)
    assert set(credits)==set(rows)
    compact(path,credits);return credits
def title(x):
    names=[x.findtext(path)or ''for path in ('work/work-title','movement-title')]
    authors=[v.text for v in x.findall('identification/creator')if v.get('type')=='composer'and v.text]
    top=[v.text for v in x.findall("credit[@page='1']/credit-words") if v.text and len(v.text)<180]
    return dict(names=names,authors=authors,header=top[:5])
def survey(x):
    doc=title(x)
    parts=x.findall('part')
    if not parts:raise ValueError('No part')
    track=[]
    for i,p in enumerate(parts):
        ms=p.findall('measure')
        staves=sorted(set(a.text or '' for a in p.findall('measure/attributes/staves')))
        staff=sorted(set(n.text or ''for n in p.findall('measure/note/staff')))
        name=next((q.findtext('part-name')for q in x.findall('part-list/score-part')if q.get('id')==p.get('id')),None)
        notes=p.findall('measure/note')
        track.append(dict(name=name,staves=staves,staff=staff,measures=len(ms),
            pitched=sum(n.find('pitch')is not None for n in notes),lyrics=any(n.find('lyric')is not None for n in notes),
            transpose=p.find('measure/attributes/transpose')is not None))
    meter=[];clues=[]
    for i,bar in enumerate(parts[0].findall('measure')):
        for element in bar.findall('attributes/time'):
            meter.append([i,element.findtext('beats'),element.findtext('beat-type')])
        for word in bar.iter('words'):
            if word.text and len(word.text)<175 and DANCE.search(normalize(word.text)):
                clues.append([i,word.text.strip()])
    doc.update(parts=track,meters=meter,dance=clues,layout='other')
    if len(track)==1 and track[0]['staves']==['2'] and track[0]['staff']==['1','2']:
        doc['layout']='pair'
    elif len(track)==1 and '3'in track[0]['staves']:doc['layout']='manuals and pedal'
    elif len(track)==1:doc['layout']='single part'
    elif len(track)==2:doc['layout']='two parts'
    elif any(t['staves']==['2']for t in track):doc['layout']='ensemble and grand staff'
    return doc
def main():
    meta=roster()
    info=prepare(meta)
    keys={v['mxl'].lstrip('./'):k for k,v in meta.items()if 'drop'not in info[k]}
    assert len(keys)==sum('drop'not in i for i in info.values())
    counts=Counter();inventory={}
    print('confirmed metadata',len(keys),flush=True)
    assert keys
    for key,raw in src.members(src.MXL,keys):
        h=hashlib.sha256(raw).hexdigest()
        try:
            xml=ET.fromstring(src.xml_bytes(raw))
            doc=survey(xml)
            counts[doc['layout']]+=1
        except (ET.ParseError,ValueError,zipfile.BadZipFile,KeyError,TypeError)as exc:
            doc={'drop':type(exc).__name__}
            counts['unusable']+=1
        inventory[key]=dict(sha256=h,**doc)
        if len(inventory)%500==0:print('inspected',len(inventory),counts,flush=True)
    surveyfile=OUT/'edition.json.gz'
    compact(surveyfile,inventory)
    report=dict(pins={p.name:digest(p)for p in (D/'PLAN.md',D/'table.json',Path(__file__))},
         records=digest(surveyfile),provenance=digest(OUT/'provenance.json.gz'),
         metadataRejected=sum('drop'in i for i in info.values()),verified=len(inventory),layouts=counts,
         inner=sum(bool(doc.get('dance'))for doc in inventory.values()))
    save(D/'survey.json',report)
    print(report,flush=True)
if __name__=='__main__':main()
