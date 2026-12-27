"""Metadata-level review of historical meter, instrumentation, divisions and title boundaries."""
from pathlib import Path
import sys,json,csv
from hashlib import sha256
from xml.etree import ElementTree as ET
sys.path.insert(0,str(Path(__file__).resolve().parent))
from catalog import OUT,bank

PAIRS={'BWV809':('130390','130391'),'BWV812':('130144','130145'),'BWV813':('130152','130157'),
       'BWV814':('130237','130179'),'BWV825':('130552','130553'),'BWV828':('130618','130619'),
       'BWV829':('130624','130625'),'Corrette2':('5475955','5476280'),'Corrette3':('5478474','5478511')}
COMPLETE={'BWV815':'762891','BWV817':'765086'}

def pool(rows):
    all_ids=set(k for group in PAIRS.values() for k in group)|set(COMPLETE.values())
    bank.verify(bank.SRC/'PDMX.csv')
    rows={k:v for k,v in rows.items() if k in all_ids}
    with (bank.SRC/'PDMX.csv').open() as f:
        for a in csv.DictReader(f):
            k=Path(a['metadata']).stem
            if k not in all_ids:
                continue
            assert a['license']=='cc-zero' and a['license_conflict']=='False'
            rows[k]=a
    assert set(rows)==all_ids
    return rows


def verify(rows):
    for k,payload in bank.members(bank.SRC/'metadata.tar.gz',{a['metadata'].lstrip('./'):k for k,a in rows.items()}):
        meta=json.loads(payload)
        assert str(meta['score']['id'])==k and rows[k]['license_url']==meta['data']['license_url']
        assert 'creativecommons.org/publicdomain/zero/1.0' in rows[k]['license_url']
        assert not meta['data'].get('opened_dispute')
        rows[k]['credit_url']='https://musescore.com/user/'+str(meta['score']['user']['id'])+'/scores/'+k
    yield from bank.members(bank.MXL,{a['mxl'].lstrip('./'):k for k,a in rows.items()})


def overview(k,raw):
    x=ET.fromstring(bank.xml_bytes(raw))
    parts=[p.findtext('part-name') for p in x.findall('part-list/score-part')]
    ms=x.findall('part')[0].findall('measure')
    times=[(i,t.findtext('beats'),t.findtext('beat-type')) for i,m in enumerate(ms) for t in m.iter('time')]
    breaks=[i for i,m in enumerate(ms) if m.find('barline/bar-style') is not None and m.findtext('barline/bar-style')=='light-heavy']
    titles=[(i,v.text) for i,m in enumerate(ms) for v in m.iter('words') if v.text and len(v.text)>2][:20]
    return dict(parts=parts,bars=len(ms),meters=times,sha256=sha256(raw).hexdigest(),breaks=breaks,titles=titles,
               staves=[p.findtext('measure/attributes/staves') for p in x.findall('part')],
               first=x.findtext('work/work-title'),id=x.tag)


if __name__=='__main__':
    rows=pool(json.loads((OUT/'candidates.json').read_bytes()))
    info={}
    for k,raw in verify(rows):
        info[k]=overview(k,raw)
        print(k,info[k]['meters'][:3],info[k]['parts'][:3],info[k]['titles'][:2],flush=True)
    bank.write(OUT/'overview.json',info)
