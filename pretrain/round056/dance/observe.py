"""R056. Read licensed local parts in memory. Save counts, never note sequences."""
from collections import Counter, defaultdict
from fractions import Fraction as Q
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree as ET
import json
import re
import sys

D = Path(__file__).resolve().parent
PRE = D.parents[1]
ROOT = PRE.parent
LOCAL = ROOT/'local/round056/dance'
sys.path.insert(0,str(PRE/'round033/bass'))
from lower import partbars, LIC, sources

PLAN = '0b1b30acb10269fab385556010ad1e0a87acb0a2103889fa4b3c8209de7370a5'
KEYS = PRE/'round050/sources/sources.json'
FOUND = ROOT/'local/round050/sources/found.json'
META = ROOT/'local/round050/sources/index50.json'
EXTRA = [
    ('41569','weiss','C','3/4',0,None), ('6120398','visee','P','3/4',0,None),
    ('5476201','corrette','C','3/4',0,None), ('96549','biber','C','3/4',0,None),
    ('5831598','pez','C','3/4',0,None), ('5374300','handel','C','3/4',0,None),
    ('5495876','bach','C','3/4',162,None),
    ('4575450','purcell','S','6/8',0,None), ('4593716','anonymous','S','6/8',0,None),
    ('4671244','anonymous','S','6/8',0,None), ('5475994','corrette','G','6/8',0,None),
    ('5477689','corrette','G','6/8',0,None), ('5481515','corrette','G','6/8',0,None),
    ('5589727','mouret','G','6/8',0,None), ('5924247','mattheson','G','6/8',125,None),
    ('6362617','vivaldi','G','6/8',0,None), ('5654326','bach','G','6/8',370,None),
    ('5549919','bach','S','12/8',116,136), ('5495876','bach','G','12/8',120,162),
    ('5003960','vivaldi','S','12/8',0,None), ('1023551','handel','S','12/8',74,85),
    ('5419742','corelli','G','12/8',0,None), ('6369303','leclair','G','12/8',179,None),
    ('6138488','pachelbel','G','12/8',57,None)
]


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def save(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False,sort_keys=True,indent=1)+'\n')


def selection():
    catalog = json.loads(FOUND.read_bytes())['candidates']
    verified = json.loads(META.read_bytes())['clear']
    ids = defaultdict(list)
    for k,v in json.loads(KEYS.read_bytes())['works'].items():
        ids[k].append(dict(v,panel='arnold' if k=='160431' else 'keys'))
    for k,composer,label,meter,lo,hi in EXTRA:
        d = catalog[k]
        assert any(i==lo and re.search({'C':'ciac|chac','P':'passac','S':'sicil','G':'gig'}[label],s,re.I)
                   for i,s in d['marks']),k
        ids[k].append(dict(panel='other', label=label,composer=composer,meter=meter,
               role='plucked' if k in ('41569','6120398') else 'first part',part=1,
               work=d['title'],bounds=[lo,hi or d['count']],instrument=d['parts'][0],
               **{key:d[key] for key in ('license','mxl','sha256','url')}))
    for k,editions in ids.items():
        for v in editions:
            assert all(v[key]==verified[k][key] for key in ('license','url','mxl'))
            assert v['sha256']==catalog[k]['sha256'] and v['license'] in LIC.values()
            v['uploader'] = v['url'].split('/user/')[1].split('/')[0]
            v['edition'] = k
            v['headings'] = catalog[k]['marks']
    return ids


def observe(bars,meter):
    n = {'3/4':3,'6/8':2,'12/8':4}[meter]
    unit = 4*Q(meter)/n
    filters = Counter()
    by_count = defaultdict(Counter)
    seen = set()
    order = sha256()
    for sig,notes,broken,cut in bars:
        if broken or cut or sig!=meter:
            filters[broken or ('boundary' if cut else 'meter')] += 1
            continue
        assert all(0<=a<b<=n*unit for a,b,m,fresh in notes)
        mask = tuple(sorted(set(a/unit for a,b,m,fresh in notes if fresh)))
        order.update(repr(mask).encode())
        if not mask or mask[0]!=0:
            filters['no_anchor'] += 1
            continue
        if len(mask)==1:
            filters['only_anchor'] += 1
            continue
        filters['counted'] += 1
        fresh = mask not in seen
        seen.add(mask)
        for i in range(1,n):
            block = by_count[len(mask),i+1]
            pulse = i in mask
            inner = any(i<t<i+1 for t in mask)
            at = unit*i
            # Any key may continue while a different key is struck on the same pulse.
            hold = any(a<=at<b and (a<at or not attack) for a,b,m,attack in notes)
            for prefix in (('','u_') if fresh else ('',)):
                block[prefix+'bars'] += 1
                block[prefix+'on'] += pulse
                block[prefix+'inside'] += inner
                block[prefix+'held_only'] += hold and not pulse
                block[prefix+'silent'] += not (pulse or hold)
    assert filters['counted'] and sum(filters.values())==len(bars)
    result = []
    for (count,beat),block in sorted(by_count.items()):
        for prefix in ('','u_'):
            assert block[prefix+'bars']==sum(block[prefix+k] for k in ('on','held_only','silent'))
        result.append(dict(count=count,beat=beat,**block))
    return dict(filters=filters,unique=len(seen),fingerprint=order.hexdigest(),cells=result)


def run():
    assert digest(D/'PLAN.md')==PLAN
    LOCAL.mkdir(parents=True,exist_ok=True)
    ids = selection()
    targets = {v[0]['mxl'].lstrip('./'):k for k,v in ids.items()}
    assert len(targets)==len(ids)
    index = {}
    observed = {}
    for k,raw in sources.members(sources.MXL,targets):
        assert all(sha256(raw).hexdigest()==d['sha256'] for d in ids[k])
        xml = ET.fromstring(sources.xml_bytes(raw))
        for d in ids[k]:
            tag = k+'-'+d['label'] if len(ids[k])>1 else k
            part = xml.findall('part')[d['part']-1]
            name = xml.findall('part-list/score-part')[d['part']-1].findtext('part-name') or ''
            assert name==d['instrument']
            if d['panel']!='other':
                assert int(part.findtext('measure/attributes/staves'))>=2
            lo,hi = d['bounds']
            bars = list(partbars(k,part,1))[lo:hi]
            assert len(bars)==hi-lo,(k,len(bars),hi-lo)
            if k=='1023551':
                words = xml.find('part').findall('measure')[hi].findall('direction/direction-type/words')
                assert 'IV Allegro' in [(w.text or '').strip() for w in words]
            data = observe(bars,d['meter'])
            index[tag] = d
            observed[tag] = data
            print(tag,d['meter'],data['filters']['counted'],flush=True)
    assert len(observed)==sum(len(a) for a in ids.values())
    assert len(set(v['fingerprint'] for v in observed.values()))==len(observed)
    save(LOCAL/'counts.json',observed)
    save(D/'editions.json',dict(works=index,counts_sha256=digest(LOCAL/'counts.json'),
        inputs={str(p.relative_to(ROOT)):digest(p) for p in
                (KEYS,META,FOUND,D/'PLAN.md',Path(__file__),PRE/'round025/dances/collect.py',
                 PRE/'round025/dances/sources.py',PRE/'round033/bass/lower.py')}))


if __name__=='__main__':
    run()
