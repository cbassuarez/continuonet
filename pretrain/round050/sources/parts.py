"""Verified keyboard upper staves of specific screened works. Read-only generator, no pitch files."""
from pathlib import Path
from hashlib import sha256
import sys,json
from xml.etree import ElementTree as ET
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]/'round033/bass'))
from lower import partbars,LIC,sources

def parts(ids=None):
    """Yield (edition_id, info, bars) for R033-compatible analysis in the caller."""
    pool=json.loads((D/'sources.json').read_bytes())['works']
    use=set(pool if ids is None else ids)
    assert use<=pool.keys()
    src={pool[k]['mxl'].lstrip('./'):k for k in use}
    for k,blob in sources.members(sources.MXL,src):
        info=pool[k]
        assert sha256(blob).hexdigest()==info['sha256'] and info['license'] in LIC.values()
        xml=ET.fromstring(sources.xml_bytes(blob))
        part=xml.findall('part')[info['part']-1]
        assert xml.findall('part-list/score-part')[info['part']-1].findtext('part-name')==info['instrument']
        assert int(part.findtext('measure/attributes/staves'))>=2
        lo,hi=info['bounds']
        measures=part.findall('measure')
        marks=lambda j:[(n.text or '').strip() for n in measures[j].findall('direction/direction-type/words')]
        if k=='897801':assert 'Sicilliano' in marks(lo) and 'Allegro assai' in marks(hi)
        if k=='762891':assert 'Gigue' in marks(lo) and hi==len(measures)
        bars=list(partbars(k,part,1))[lo:hi]
        assert len(bars)==hi-lo
        assert any(meter==info['meter'] for meter,*_ in bars)
        yield k,info,bars
