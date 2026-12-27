"""Keep the signed PDMX decisions and older work groups. Inspect only keyboard staves."""
from pathlib import Path
from collections import Counter,defaultdict
from hashlib import sha256
import sys,json,re
D=Path(__file__).resolve().parent
R=D.parent/'round074'
B=D.parent/'round026/banks/editions.json'
PULSE=D.parent/'round056/pulse/inventory.json'
JOINS=D.parent/'round062/written/inventory.json'
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(R))
from score74 import score
from cache74 import file
def load(p):return json.loads(p.read_bytes())
def digest(p):return sha256(p.read_bytes()).hexdigest()
def group(r):
    k=r['group']
    if re.fullmatch(r'BWV\d+',k):return 'bach'
    if re.fullmatch(r'K\d+',k):return 'scarlatti'
    if re.fullmatch(r'HWV\d+',k):return 'handel'
    return {'6254817':'couperin','5601664':'lully','5909342':'daquin',
            '5635537':'couperin','5540620':'froberger','5604350':'lully'}[r['file']]
def split(author,k):
    if author not in ('bach','scarlatti'):return 'composer'
    n=int(sha256(('R098/'+author+'/'+k).encode()).hexdigest(),16)
    return 'work'if n%5==0 else'fit'
def uploader(r):
    p=re.search(r'/user/(\d+)/scores/',r['url'])
    return p[1]if p else None
def roster():
    old=[r for r in load(B)if r['source']=='pdmx'and r['split']=='train'and not r.get('reject')]
    assert len(old)==129
    data={}
    def enter(k,r,author,arm,license):
        assert k.isdigit()and k not in data and '988'not in r['group']and 'goldberg'not in r['title'].lower()
        assert license in ('https://creativecommons.org/publicdomain/zero/1.0/',
                           'https://creativecommons.org/publicdomain/mark/1.0/')
        assert r['sha256']==digest(file(k))
        data[k]=dict(author=author,work=r['group'],source='R074'if arm=='check'else'R026',
                     sha256=r['sha256'],uploader=uploader(r),license=license,arm=arm)
    earlier=load(PULSE)['files']
    dropped=load(JOINS)['dropped']
    for r in old:
        a=group(r);k=r['file']
        assert r['license']in ('cc-zero','publicdomain')
        arm=split(a,r['group'])
        if k in earlier:
            assert earlier[k]['sha256']==r['sha256']
            if not earlier[k]['group'].startswith('fit|'):arm='reserved'
        elif arm!='composer':arm='reserved'
        if k in dropped:arm='reserved'
        enter(k,r,a,arm,r['license_url'])
    docs=load(R/'credits.json')
    for k,r in load(R/'harvest.json')['checks'].items():
        if r['pool']=='keyboard'and r.get('scope')=='new'and not r.get('drop'):
            entry=docs[k]
            assert entry['author']==r['author'] and entry['group']==r['group']
            enter(k,entry,r['author'],'check',entry['license'])
    assert len(data)==138
    authors={r['author']for r in data.values()if r['arm']!='check'}
    upload={r['uploader']for r in data.values()if r['arm']!='check'}
    for r in data.values():
        if r['arm']=='check':
            r['strict']=r['author']not in authors and bool(r['uploader'])and r['uploader']not in upload
    return data

def play(k,r):
    q,tracks=score(k,r)
    if len(tracks)!=1 or {n.staff for n in tracks[0].keys}!={1,2}:raise ValueError('parts')
    p=tracks[0]
    if any('cross-staff'in n.flags for n in p.keys):raise ValueError('cross-staff tie')
    if not all(n.on<n.off<=p.bars[-1].end for n in p.keys):raise ValueError('clock')
    if not all(a.end==b.at for a,b in zip(p.bars,p.bars[1:])):raise ValueError('timeline')
    return q,p

def survey():
    records=roster();summary=defaultdict(Counter);works=defaultdict(set);meters=defaultdict(Counter)
    for k,r in records.items():
        arm=r['arm'];s=summary[arm]
        s['input']+=1
        if arm=='reserved':continue
        if arm=='check':
            s['strict']+=r['strict']
            continue
        try:q,p=play(k,r)
        except ValueError as err:
            r['drop']=str(err);s['reject:'+str(err)]+=1
            continue
        s['accepted']+=1
        works[arm].add((r['author'],r['work']))
        s['bars']+=len(p.bars);s['ties']+=sum(n.tied for n in p.keys)
        s['upper']+=sum(n.staff==1 for n in p.keys)
        s['lower']+=sum(n.staff==2 for n in p.keys)
        for b in p.bars:
            if not b.short:meters[arm][f'{b.n}/{b.d}']+=1
            else:s['incomplete']+=1
    for arm,groups in works.items():summary[arm]['groups']=len(groups)
    return dict(pins={str(p.relative_to(D.parent)):digest(p)for p in [D/'PLAN.md',Path(__file__),PULSE,JOINS,R/'harvest.json',
        R/'credits.json',B,R/'score74.py',R/'cache74.py']},records=records,summary=summary,meters=meters)
def validated():
    doc=load(D/'editions.json')
    for p in [D/'PLAN.md',Path(__file__),PULSE,JOINS,R/'harvest.json',R/'credits.json',B,R/'score74.py',R/'cache74.py']:
        assert doc['pins'][str(p.relative_to(D.parent))]==digest(p)
    assert {k:{a:b for a,b in r.items()if a!='drop'}for k,r in doc['records'].items()}==roster()
    return doc['records']
if __name__=='__main__':
    doc=survey()
    for arm,s in doc['summary'].items():print(arm,s,doc['meters'].get(arm))
    (D/'editions.json').write_text(json.dumps(doc,indent=1)+'\n')
