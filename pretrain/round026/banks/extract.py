"""A single pass over each pinned archive. Numeric features alone stay in private shards."""
from collections import Counter,defaultdict
from hashlib import blake2b,sha256
import gzip,json
from itertools import chain
import resource
from zipfile import BadZipFile
from xml.etree.ElementTree import ParseError
import scores as s

DATA=s.OUT/'features'
TRILLS={'ornamentShortTrill','ornamentTrill','ornamentTremblement','ornamentUpPrall',
        'trill-mark','inverted-mordent'}
MORDENTS={'ornamentMordent','mordent'}
TURNS={'ornamentTurn','ornamentTurnInverted','turn','inverted-turn','delayed-turn','delayed-inverted-turn'}
FIELDS=('task','bar','pulse','beat','length','prev_length','prev','next','count','family','early','join','grace','layer','coheads','top')
# Values count ticks or semitones. None means unavailable, not a repeated note.
CLASSES={'sign':('plain','trill','mordent','turn','grace','other'),
         'path':('direct','wide','alternation','reversal','run','mixed')}


def ink(n):
    if not n.marks:
        return 'grace' if n.before or n.after else 'plain'
    if len(n.marks)>1 or n.before or n.after:
        return 'other'
    mark=n.marks[0]
    return 'trill' if mark in TRILLS else 'mordent' if mark in MORDENTS else 'turn' if mark in TURNS else 'other'


def route(keys):
    if len(keys)==2:
        return 'direct'
    steps=[n-m for m,n in zip(keys,keys[1:])]
    if any(abs(i)>2 for i in steps):
        return 'wide'
    if 0 in steps:
        return 'mixed'
    if len(set(keys))==2:
        return 'alternation'
    if min(steps)<0<max(steps):
        return 'reversal'
    return 'run'


def join(i):
    return 'repeat' if i==0 else 'down' if i in (-1,-2) else 'up' if i in (1,2) else 'leap'


def link(l,r):
    return (l is not None and r is not None and not l.reject and not r.reject
            and l.end==r.t and l.part==r.part and l.v==r.v and l.pulse==r.pulse and l.bar==r.bar)


def opportunities(notes,totals,labels):
    voices=defaultdict(list)
    for n in notes:
        assert 0<=n.m<=127 and n.end>n.t
        if not 0<=n.beat<n.bar:
            n.reject='beat'
        voices[n.v].append(n)
    at=defaultdict(list)
    for n in notes:
        at[n.t].append(n.m)
    for line in voices.values():
        line.sort(key=lambda x:x.t)
        for a,b in zip(line,line[1:]):
            if a.end>b.t:
                a.reject=b.reject='overlap'
        for i,n in enumerate(line):
            totals['heads']+=1
            if n.reject:
                totals[n.reject]+=1
                continue
            p=line[i-1] if i and link(line[i-1],n) else None
            q=line[i+1] if i+1<len(line) and link(n,line[i+1]) else None
            if at[n.t].count(n.m)>1:
                totals['doubled']+=1
                continue
            label=ink(n)
            layer=[n.v,len(at[n.t]),int(n.m==max(at[n.t]))]
            labels.update(n.marks)
            if n.before:
                labels['pre_grace_hosts']+=1
            if n.after:
                labels['after_grace_hosts']+=1
            # First sign task sees only written melody, never a grace tag or a key from that grace.
            pre=[n.bar,n.pulse,n.beat,n.end-n.t,p.end-p.t if p else None,n.m-p.m if p else None]
            yield ['sign',*pre,q.m-n.m if q else None,len(n.before)+len(n.after),label,None,None,
                   join(n.m-n.before[-1]) if n.before and not n.after else None,*layer]
            if n.beat%n.pulse or n.beat+n.pulse>n.bar or not q:
                continue
            j=i+1
            while line[j].t<n.t+n.pulse and j+1<len(line) and link(line[j],line[j+1]):
                j+=1
            if line[j].t!=n.t+n.pulse:
                continue
            goal=line[j]
            if goal.beat!=(n.beat+n.pulse)%n.bar:
                continue
            members=line[i:j+1]
            if any(x.marks or x.before or x.after for x in members):
                totals['also_marked']+=1
                continue
            # The host's *actual* smaller written duration gives away a division. Mask it.
            pre[3]=n.pulse
            yield ['path',*pre,goal.m-n.m,j-i-1,route([x.m for x in members]),
                   int(2*(q.t-n.t)<n.pulse) if j>i+1 else None,
                   join(goal.m-line[j-1].m) if j>i+1 else None,None,*layer]


def sha(data):
    return sha256(data).hexdigest()


def fingerprint(notes):
    # Highest head at each written time, ignoring transposition and global time scaling.
    heads={}
    for n in notes:
        heads[n.t]=max(n.m,heads.get(n.t,-1))
    seq=sorted(heads.items())
    if len(seq)<2:
        return None,set()
    def tag(section):
        t0,m0=section[0]
        unit=section[1][0]-t0
        parts=[(m-m0,round((t-t0)/unit,5)) for t,m in section]
        return blake2b(repr(parts).encode(),digest_size=16).digest()
    stamps=set()
    for i in range(len(seq)-16):
        chunk=seq[i:i+17]
        if len({m for _,m in chunk})>=5:
            stamps.add(tag(chunk))
    return tag(seq),stamps


def write(path,data):
    path.write_text(json.dumps(data,indent=1,sort_keys=True,allow_nan=False,ensure_ascii=False)+'\n')


def shard(info):
    return DATA/(info['source']+'-'+info['file']+'.json.gz')


def train(item):
    return item['split']=='train'


def deduplicate(items,profiles):
    # Reserve held editions first. Longer sources take priority within a source tier.
    def sortkey(row):
        return (train(row),row['exposure']=='added',-row.get('n',0),row['source'],row['file'])
    reserved=set()
    seen=set()
    full=set()
    groups=set()
    for row in sorted(items,key=sortkey):
        if row.get('reject'):
            continue
        h,profile=profiles.pop(id(row))
        intersection=len(profile&seen)
        row['profile']=dict(grams=len(profile),shared=intersection,held=len(profile&reserved))
        if h in full:
            row['reject']='full_match'
        elif train(row) and (row['group'] in groups or profile&reserved):
            row['reject']='held_overlap'
        elif not profile:
            row['reject']='short_profile'
        elif intersection*5>=len(profile):
            row['reject']='phrase_match'
        else:
            full.add(h)
            seen.update(profile)
            if not train(row):
                groups.add(row['group'])
                reserved.update(profile)


def summarize(items,by):
    result={}
    for r in items:
        key=by(r)
        z=result.setdefault(key,dict(kept=0,rejected=Counter(),groups=set(),sign=Counter(),
                                      path=Counter(),upper=Counter(),raw=Counter()))
        if 'reject' in r:
            z['rejected'][r['reject']]+=1
            continue
        z['kept']+=1
        z['groups'].add(r['group'])
        for name in ('sign','path','upper','raw'):
            z[name].update(r[name])
    for z in result.values():
        z['groups']=len(z['groups'])
    return result


def main():
    DATA.mkdir(parents=True,exist_ok=True)
    archives={}
    files=[]
    catalog=Counter()
    profiles={}
    report=dict(fields=FIELDS,inputs={str(k.relative_to(s.ROOT)):v for k,v in s.PINS.items()},
                dcml=archives,pdmx=s.pdmx.PINS,catalog=catalog,
                v20={k:v for k,v in s.load(s.V20).items() if k in ('eligible','code')})
    for row,read in chain(s.dcml(archives),s.mxls(catalog)):
        files.append(row)
        if row['split']=='exclude':
            row['reject']='reserved'
            continue
        try:
            heads=read()
        except (TypeError,ValueError,ParseError,BadZipFile,ZeroDivisionError) as err:
            row['reject']=str(err)[:100] if type(err)==ValueError else type(err).__name__
            continue
        totals,labels=Counter(),Counter()
        rows=list(opportunities(heads,totals,labels))
        if not rows:
            row['reject']='empty'
            continue
        profiles[id(row)]=fingerprint(heads)
        data=json.dumps(rows,separators=(',',':')).encode()
        row.update(sha=sha(data),n=len(rows),upper=totals,raw=labels)
        for task in CLASSES:
            row[task]=Counter(a[9] for a in rows if a[0]==task)
        shard(row).write_bytes(gzip.compress(data,compresslevel=3,mtime=0))
    s.overlap(files)
    deduplicate(files,profiles)
    report.update(total=summarize(files,lambda r:r['split']),by_source=summarize(files,lambda r:r['source']+'/'+r['split']),
                  by_exposure=summarize(files,lambda r:r['exposure']+'/'+r['split']))
    write(s.HERE/'editions.json',files)
    report['editions']=sha((s.HERE/'editions.json').read_bytes())
    write(s.HERE/'inventory.json',report)
    for k,r in report['by_source'].items():
        print(k,r['groups'],r['kept'],sum(r['sign'].values()),sum(r['path'].values()),r['rejected'])
    print('maxrss',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)


if __name__=='__main__':
    main()
