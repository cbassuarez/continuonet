"""Audit official local metadata and inspect heading cues, retaining no MusicXML."""
from collections import Counter
from hashlib import sha256
import json
import re
from xml.etree import ElementTree as ET
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from survey import OUT,PRE,sources,strip,MARK
LIC={'cc-zero':'https://creativecommons.org/publicdomain/zero/1.0/',
     'publicdomain':'https://creativecommons.org/publicdomain/mark/1.0/'}
REVIEW={'5495876','5549919','5706662','6086760','5668511','5912290','32540','5954695'}


def clear(pool):
    approved={}
    skipped=Counter()
    targets={r['metadata'].lstrip('./'):k for k,r in pool.items()}
    assert len(targets)==len(pool)
    for k,raw in sources.members(sources.SRC/'metadata.tar.gz',targets):
        o=json.loads(raw)
        score,d=o['score'],o['data']
        r=pool[k]
        if str(score['id'])!=k or d.get('opened_dispute') or d.get('license_url')!=r['license_url'] or r['license_url']!=LIC[r['license']]:
            skipped['missing_or_conflicting_metadata']+=1
            continue
        approved[k]=dict(mxl=r['mxl'],title=r['title'],license=r['license_url'],
                         url='https://musescore.com/user/'+str(score['user']['id'])+'/scores/'+k)
    return approved,skipped


def inspect(k,raw):
    xml=ET.fromstring(sources.xml_bytes(raw))
    captions=[n.text or '' for n in xml.findall('credit/credit-words')]
    captions.extend([xml.findtext('work/work-title') or '',xml.findtext('movement-title') or ''])
    names=[n.text for n in xml.findall('part-list/score-part/part-name')]
    part=xml.find('part')
    if part is None:
        return {}
    ms=part.findall('measure')
    markers=[]
    timeline=[]
    for j,m in enumerate(ms):
        for el in m.findall('direction/direction-type/words')+m.findall('direction/direction-type/rehearsal'):
            text=el.text or ''
            if MARK.search(strip(text))or k in REVIEW:
                markers.append([j,text[:84]])
        for ts in m.findall('attributes/time'):
            timeline.append([j,ts.findtext('beats'),ts.findtext('beat-type')])
    headings=[v[:90] for v in captions if MARK.search(strip(v)) or k in REVIEW and v.strip()]
    if not headings and not markers and k not in REVIEW:
        return {}
    return dict(headings=headings,markers=markers,parts=names,count=len(ms),
                meters=timeline,staves=[n.findtext('measure/attributes/staves')for n in xml.findall('part')],
                sha256=sha256(raw).hexdigest())


def run():
    data=json.loads((OUT/'metadata.json').read_bytes())
    rows=data['rows']
    pool={k:r for k,r in rows.items() if k in REVIEW or r['why']['suite'] or r['why']['number']}
    credits,skipped=clear(pool)
    print(len(pool),len(credits),skipped,flush=True)
    targets={r['mxl'].lstrip('./'):k for k,r in credits.items()}
    assert len(targets)==len(credits)
    found={}
    for k,raw in sources.members(sources.MXL,targets):
        try:
            r=inspect(k,raw)
        except (ValueError,ET.ParseError,AssertionError):
            skipped['xml_unavailable']+=1
            print('Excluded unreadable',k,flush=True)
            continue
        if r:
            found[k]=dict(credits[k],**r)
    data['counts'].update(surveyed=len(pool),approved=len(credits),**skipped)
    sources.write(OUT/'survey.json',dict(counts=data['counts'],candidates=found))
    print('Found headings or manual checks',len(found))


if __name__=='__main__':
    run()
