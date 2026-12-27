"""Recreate R033 pulse labels for external evaluation only. No MusicXML retained."""
from collections import Counter
from hashlib import sha256
from importlib.util import spec_from_file_location,module_from_spec
from pathlib import Path
import json,sys
from xml.etree import ElementTree as ET
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from survey import PRE,OUT,sources
from lower import partbars
from headings import LIC

PARENT=PRE/'round033'
FROZEN='1397881ebe055f4d76bf86b7a7bf5e951e0a7d5cf3c01a8dbf86163facf9ebbb'


def extraction():
    spec=spec_from_file_location('official_collect33',PARENT/'collect.py')
    mod=module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.prior.HERE==PRE/'round025/dances'
    return mod


def run():
    official=extraction()
    assert official.digest(PARENT/'inventory.json')==FROZEN
    assert official.read(PARENT/'inventory.json')['code']==official.digest(PARENT/'collect.py')
    entries=official.read(HERE/'sources.json')['candidates']
    lower=official.read(HERE/'results.json')['works']
    targets={entries[k]['mxl'].lstrip('./'):k for k in ('1023551','897801')}
    inventory={}
    for k,raw in sources.members(sources.MXL,targets):
        item=lower[k]
        digest=sha256(raw).hexdigest()
        assert digest==entries[k]['sha256']==item['credit']['sha256']
        assert entries[k]['license']in LIC.values()
        xml=ET.fromstring(sources.xml_bytes(raw))
        start,stop=item['bounds']
        names=[n.findtext('part-name') for n in xml.findall('part-list/score-part')]
        parts=xml.findall('part')
        first=parts[0].findall('measure')
        cue=lambda i:[n.text.strip()for n in first[i].findall('direction/direction-type/words')if n.text]
        if k=='1023551':
            assert (start,stop)==(74,85) and 'III Siciliana'in cue(start) and 'IV Allegro'in cue(stop)
            assert names==['Altblockflöte','Cembalo','Cembalo']
            labels=[('handel',2,'primary'),('handel_lower',3,'sensitivity')]
            meter='12/8'
        else:
            assert (start,stop)==(213,270) and 'Sicilliano'in cue(start) and 'Allegro assai'in cue(stop)
            assert len(parts)==1 and parts[0].findtext('measure/attributes/staves')=='2'
            labels=[('bach',1,'primary')]
            meter='6/8'
        for who,i,role in labels:
            part=parts[i-1]
            assert [m.get('number') for m in part.findall('measure')]==[m.get('number') for m in first]
            bars=list(partbars(k,part,1))[start:stop]
            assert len(bars)==stop-start and all(r[0]==meter for r in bars)
            rows=list(official.rows(bars))
            assert rows and all(r[0]==meter for r in rows)
            why=Counter(broken or ('cut'if cut else 'used')for _,_,broken,cut in bars)
            # The likelihood and diagnostic summaries are order-independent after extraction.
            counts=Counter(tuple(r)for r in rows)
            inventory[who]=dict(id=k,composer=item['composer'],part=i,staff=1,role=role,
                label='S',meter=meter,bounds=[start,stop],bars=dict(why),sha256=digest,
                pulses=len(rows),unique=sum(r[-1]for r in rows),
                cells=[[*r,n] for r,n in sorted(counts.items())])
    assert len(inventory)==3
    OUT.mkdir(parents=True,exist_ok=True)
    sources.write(OUT/'external.json',inventory)
    print({k:{a:v[a]for a in ('pulses','unique','bars')} for k,v in inventory.items()})


if __name__=='__main__':
    assert __debug__
    run()
