"""One archive pass. Only summaries and private numeric feature shards are written."""
from collections import Counter,defaultdict
from fractions import Fraction as Q
from hashlib import sha256
import gzip,json,resource,sys,time
from pathlib import Path
from types import SimpleNamespace
from xml.etree import ElementTree as ET
from zipfile import BadZipFile
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from screen28 import CATALOG,OUT,ROOT,pin,catalog,pdmx,old,classic,asap,PINS

PPQ=old.PPQ
SHARDS=OUT/'features'
FIELDS=['d','beat','bar','pulse','n','low','high','gap','last_high_step','last_low_step',
        'last_duration','space','common','black','lower_gap','lower_count','mark','both']
PROBLEMS=(ValueError,TypeError,BadZipFile,ET.ParseError,ZeroDivisionError,KeyError,IndexError)
def digest(raw):
    return sha256(raw).hexdigest()


def streams(counts):
    records,c=catalog()
    counts.update(c)
    metadata={r.pop('metadata'):r for r in records}
    assert len(metadata)==len(records)
    for r,raw in pdmx.members(pdmx.SRC/'metadata.tar.gz',metadata):
        info=json.loads(raw)['data']['score']
        assert info['license']==r['license'] and info['url'].split('/')[-1]==r['file']
        r['url']=info['url']
    source=json.loads(CATALOG.read_bytes())
    original=[r for r in source if r.get('member') and not r.get('reject')]
    items={r['member']:r for r in records}
    for r in original:
        # The old cohort is used for measurement. Keep its original rights and references.
        items[r['member']]={k:r[k] for k in ('file','group','member','license','url','sha256')}
        items[r['member']].update(source='prior',composer='R026',split=r['split'])
    assert len(items)==len(records)+len(original)
    counts.update(selected=len(records),old_musicxml=len(original))
    print('streaming',counts,flush=True)
    for r,raw in pdmx.members(pdmx.MXL,items):
        assert r['license'] in ('cc-zero','publicdomain')
        assert r.get('sha256') in (None,digest(raw))
        r.update(sha256=digest(raw))
        try:
            data=pdmx.xml_bytes(raw)
        except PROBLEMS as err:
            r['reject']='archive member '+type(err).__name__
            data=b''
        yield r,data
    print('PDMX complete',flush=True)
    for r,data in asap():
        r.update(sha256=digest(data))
        yield r,data


def read_rolls(data):
    if b'<!ENTITY' in data.upper():
        raise ValueError('entity')
    root=ET.fromstring(data)
    part,=root.findall('part')
    if part.findtext('measure/attributes/staves')!='2' or part.find('.//transpose') is not None:
        raise ValueError('staves or transposition')
    base=0
    division=bar=pulse=None
    prev=None
    rows=[]
    heads=[]
    stats=Counter()
    for measure in part.findall('measure'):
        if any(b.get('location')=='left' for b in measure.findall('barline')):
            prev=None
        pos=end=0
        graces=set()
        prior=None
        attacks=defaultdict(list)
        for n in measure:
            if n.tag=='attributes':
                if n.find('time') is not None:
                    bar,pulse=old.meter(int(n.findtext('time/beats')),int(n.findtext('time/beat-type')))
                    prev=None
                if n.find('divisions') is not None:
                    division=int(n.findtext('divisions'))
                if n.findtext('staves','2')!='2':
                    raise ValueError('staff change')
                continue
            if n.tag not in ('note','backup','forward'):
                continue
            if not bar or not division:
                raise ValueError('time or divisions')
            if n.find('grace') is not None:
                graces.add(pos)
                continue
            d=old.tick(Q(int(n.findtext('duration')),4*division))
            if n.tag!='note':
                pos+=d if n.tag=='forward' else -d
                if pos<0:
                    raise ValueError('backup')
                prior=None
                end=max(pos,end)
                continue
            chord=n.find('chord') is not None
            if not chord:
                prior=pos
                pos+=d
            if prior is None or d<=0:
                raise ValueError('invalid onset')
            end=max(end,prior+d)
            if n.find('rest') is not None:
                continue
            staff=int(n.findtext('staff'))
            if staff not in (1,2):
                raise ValueError('staff')
            key=12*(1+int(n.findtext('pitch/octave')))+'C D EF G A B'.index(n.findtext('pitch/step'))
            key+=int(n.findtext('pitch/alter','0'))
            if not 0<=key<=127:
                raise ValueError('pitch')
            tied=n.find('tie') is not None or n.find('notations/tied') is not None
            bad=tied or n.get('print-object')=='no' or n.find('cue') is not None or n.find('notations/non-arpeggiate') is not None
            mark=n.find('notations/arpeggiate') is not None
            attacks[prior].append((staff,key,n.findtext('voice','1'),d,bad,mark))
            if staff==1:
                heads.append(SimpleNamespace(t=base+prior,m=key))
        if end<=0:
            raise ValueError('empty bar')
        if end!=bar:
            prev=None
            base+=end
            continue
        for t,notes in sorted(attacks.items()):
            upper=[v for v in notes if v[0]==1]
            lower=[v for v in notes if v[0]==2]
            if not upper:
                continue
            keys=sorted(x[1] for x in upper)
            n=len(keys)
            d=upper[0][3]
            if n>=3:
                stats['raw_grips']+=1
                stats['raw_marks']+=int(any(x[-1] for x in upper))
            if (any(x[4] for x in upper) or t in graces or len(set(keys))!=n
                 or any(x[2:4]!=upper[0][2:4] for x in upper)):
                prev=None
                continue
            if 3<=n<=5:
                marks=int(any(x[5] for x in upper))
                both=int(any(x[5] for x in lower))
                if prev is not None:
                    pd,pt,pk=prev
                    move=[keys[-1]-pk[-1],keys[0]-pk[0],pd,base+t-pt-pd,len(set(pk)&set(keys))]
                else:
                    move=[None]*5
                low=keys[0]-max(x[1] for x in lower) if lower else None
                rows.append([d,t,bar,pulse,n,keys[0],keys[-1],max(b-a for a,b in zip(keys,keys[1:])),
                     *move,sum(k%12 in (1,3,6,8,10) for k in keys),low,len(lower),marks,both])
            prev=d,base+t,keys
        if any(b.get('location')!='left' for b in measure.findall('barline')):
            prev=None
        base+=end
    return rows,heads,stats


def file_of(r):
    return SHARDS/(r['source']+'-'+r['file']+'.json.gz')


def parse(r,data):
    rolls,heads,stats=read_rolls(data)
    sig=classic.fingerprint(heads)
    r.update(grips=len(rolls),marked=sum(a[-2] for a in rolls),raw=stats,heads=len(heads),
             both=sum(a[-2]*a[-1] for a in rolls))
    signs=[]
    try:
        keys=old.read_xml(data)
        counts,labels=Counter(),Counter()
        signs=[a for a in classic.opportunities(keys,counts,labels) if a[0]=='sign']
    except (AssertionError,*PROBLEMS) as err:
        r['sign_reject']=str(err)[:70] or type(err).__name__
    r.update(signs=len(signs),marks=sum(1 for a in signs if a[9]!='plain'))
    raw=json.dumps([signs,rolls],separators=(',',':')).encode()
    r['features']=digest(raw)
    file_of(r).write_bytes(gzip.compress(raw,compresslevel=2,mtime=0))
    return sig


def dedup(records,profiles):
    # R026 remains intact. No new file replaces one of its performances or held works.
    past,past_held,full=set(),set(),set()
    original=json.loads(CATALOG.read_bytes())
    prior={(r['source'],r['file']):r for r in original if 'reject' not in r}
    def add(profile,reserve):
        h,s=profile
        if h:
            full.add(h)
        past.update(s)
        if reserve:
            past_held.update(s)
    for row,fn in old.dcml({}):
        key=row['source'],row['file']
        if key in prior:
            add(classic.fingerprint(fn()),row['split']!='train')
    old_ids={r['file']:r for r in original if 'member' in r and 'reject' not in r}
    for r in records:
        if r['source']!='prior':
            continue
        q=old_ids[r['file']]
        assert not r.get('reject'),r
        assert r['signs']==sum(q['sign'].values()) and r['marks']==r['signs']-q['sign'].get('plain',0),r
        add(profiles.pop(id(r)),r['split']!='train')
    seen,held=set(),set()
    def key(r):
        return (r['split']=='train',-r.get('heads',0),r['source'],r['file'])
    for r in sorted(records,key=key):
        if r['source']=='prior' or 'reject' in r:
            continue
        h,s=profiles.pop(id(r))
        r['grams']=len(s)
        r['shared_old']=len(s&past)
        r['shared']=len(s&seen)
        r['held_match']=len((s&held)|(s&past_held))
        if not h or not s:
            r['reject']='short'
        elif h in full:
            r['reject']='whole duplicate'
        elif r['shared_old']:
            r['reject']='prior phrase'
        elif r['split']=='train' and r['held_match']:
            r['reject']='reserved overlap'
        elif 5*r['shared']>=len(s):
            r['reject']='edition overlap'
        else:
            full.add(h)
            seen.update(s)
            if r['split']!='train':
                held.update(s)


def summarize(records,by):
    out={}
    groups=defaultdict(set)
    for r in records:
        name=by(r)
        z=out.setdefault(name,Counter())
        z['files']+=1
        if 'reject' in r:
            z['excluded']+=1
            continue
        groups[name].add(r['group'])
        z.update({k:r[k] for k in ('signs','marks','grips','marked','both','heads')})
    for k in out:
        out[k]['groups']=len(groups[k])
    return out


def dump(file,data):
    file.write_text(json.dumps(data,indent=1,allow_nan=False,ensure_ascii=False,sort_keys=True)+'\n')


def main():
    start=time.perf_counter()
    pin()
    SHARDS.mkdir(parents=True,exist_ok=True)
    counts=Counter()
    records=[]
    profiles={}
    for r,data in streams(counts):
        records.append(r)
        if r.get('reject'):
            continue
        try:
            profiles[id(r)]=parse(r,data)
        except (AssertionError,*PROBLEMS) as err:
            r['reject']='parse '+str(err)[:70]
        if len(records)%75==0:
            print('Parsed',len(records),flush=True)
    new=[r for r in records if r['source']=='pdmx']
    old.overlap(new)
    dump(OUT/'staging.json',records)
    dedup(records,profiles)
    assert not {r['group'] for r in records if r['split']=='train'}&{r['group'] for r in records if r['split']!='train'}
    dump(OUT/'editions.json',records)
    # Public ledger has identifiers, catalogue numbers and digests, no encoded music.
    ledger=[{k:v for k,v in r.items() if k not in ('metadata','credit','title','member')} for r in records]
    dump(HERE/'ledger.json',ledger)
    report=dict(pins={str(k.relative_to(ROOT)):v for k,v in PINS.items()},pdmx=pdmx.PINS,catalog=counts,
        sha256=digest((HERE/'ledger.json').read_bytes()),excluded=Counter(r['reject'] for r in records if 'reject' in r),
        totals=summarize(records,lambda r:('R026' if r['source']=='prior' else 'new')+'/'+r['split']),
        composer=summarize(records,lambda r:r['composer']),archive=summarize(records,lambda r:r['source']+'/'+r['split']),
        maxrss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,seconds=round(time.perf_counter()-start,2))
    print(report['totals'],report['excluded'],report['maxrss'],report['seconds'])
    dump(HERE/'inventory.json',report)


if __name__=='__main__':
    main()
