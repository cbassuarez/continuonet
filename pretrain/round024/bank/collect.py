"""Stream the local R010/011 PDMX files, retaining only numeric attacks privately."""
from collections import Counter, defaultdict
import csv
from dataclasses import replace
from hashlib import file_digest, sha256
import gzip
import json
from pathlib import Path
import re
import sys
import tarfile
from zipfile import ZipFile, BadZipFile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'pretrain/specials/left'))
import extract
DATA=ROOT/'local/round024/bank'
TEN=ROOT/'local/pretrain/round-010/sources'
ARCHIVE=ROOT/'local/pretrain/round-011/sources/mxl.tar.gz'
INDEX=TEN/'PDMX.csv'
HASH={'PDMX.csv':'30392ccf38bb63ce70e7afae70f9c88c',
      'mxl.tar.gz':'49ffd75ecf5489c0be6d41182eb11ff7'}
OLD='b1ec2360477897111768d91f214a6fd55d1351718ad57b77e8b927d39ea16ab8'


def old():
    data=(extract.DATA/'rows.jsonl').read_bytes()
    assert sha256(data).hexdigest()==OLD
    return [r for line in data.splitlines() if (r:=json.loads(line))['domain']=='keyboard']


def eligible(row):
    if (row['license'] not in ('publicdomain','cc-zero') or row['license_conflict']!='False'
        or row['tracks'] not in ('0','1','2','4','6','7','19','46')):
        return
    title=row['title'].lower()
    if re.search('arrang|adapt|medley|remix|fantasy on|simplif|exercise|transcri|after |inspired',title):
        return
    bwv=re.search(r'\bbwv[. ]*(\d{3,4})\b',title)
    if bwv:
        k=int(bwv[1])
        if 818<=k<=994 and k not in (*range(825,831),933,944,992):
            return 'BWV'+str(k),'train'
    scarlatti=re.search(r'\bk[. ]*(\d{1,3})\b',title)
    if 'scarlatti' in title and scarlatti and 100<int(scarlatti[1])<=555:
        return 'K'+str(int(scarlatti[1])),'train'
    bux=re.search(r'buxwv[. ]*(\d{3})\b',title)
    if 'buxtehude' in title and (bux or 'capricciosa' in title):
        return 'BuxWV'+('250' if 'capricciosa' in title else bux[1]),'external'
    if 'rameau' in title and ('premier livre' in title or 'suite en' in title):
        return 'Rameau-'+('I' if 'premier livre' in title else 'suite'),'external'


def candidates():
    csv.field_size_limit(2**26)
    expected={r['key']:r for r in json.loads((TEN/'pdmx.json').read_bytes())['files']}
    for path in (INDEX,ARCHIVE):
        item=expected[path.name]
        assert item['size']==path.stat().st_size
        with path.open('rb') as f:
            assert item['checksum']=='md5:'+HASH[path.name]=='md5:'+file_digest(f,'md5').hexdigest()
    matches={}
    with INDEX.open() as f:
        for row in csv.DictReader(f):
            info=eligible(row)
            if not info:
                continue
            key=Path(row['metadata']).stem
            if key in extract.MANIFEST['pdmx']:
                continue
            name=row['mxl'].lstrip('./')
            assert name not in matches
            matches[name]=dict(file='pdmx/'+key,group=info[0],split=info[1],license=row['license'],
                               track=row['tracks'],title=row['title'],member=name)
    print('selected',len(matches),flush=True)
    return matches


def rows(notes,s,d):
    if s==1:
        notes=[replace(n,key=127-n.key) for n in notes]
    for r in extract.opportunities(notes,s,d):
        if s==1:
            for k in ('bass','prev','nxt'):
                if r['x'][k] is not None:
                    r['x'][k]=127-r['x'][k]
        yield r


def gather():
    matches=candidates()
    with tarfile.open(ARCHIVE,'r|gz',bufsize=524288) as z:
        for f in z:
            name=f.name.lstrip('./')
            if name not in matches or not f.isfile():
                continue
            info=matches.pop(name)
            assert f.size<8_000_000
            raw=z.extractfile(f).read()
            info.update(sha256=extract.digest(raw))
            counts=Counter()
            try:
                notes,bottom=extract.read_mxl(raw,counts)
                if {n.staff for n in notes}!={1,2}:
                    raise ValueError('staves')
                pair=[list(rows(notes,s,counts)) for s in (2,1)]
            except (AssertionError,ValueError,TypeError,ZeroDivisionError,BadZipFile,
                    extract.ET.ParseError,KeyError) as err:
                info.update(reject=type(err).__name__)
                pair=[]
            yield info,pair
    assert not matches
    key='scarlatti_sonatas'
    source=extract.MANIFEST['dcml'][key]
    data=ROOT/'local/pretrain/round-009/sources'/source['file']
    assert extract.digest(data.read_bytes())==source['sha256']
    with ZipFile(data) as z:
        assert z.comment.decode()==source['revision']
        for name in sorted(n for n in z.namelist() if n.endswith('.chords.tsv')):
            work=Path(name).name.split('.')[0]
            if int(work[1:])<=60:
                continue
            info=dict(file=key+'/'+work,group=work,split='fresh',license='DCMLab')
            counts=Counter()
            notes,bottom=extract.read_dcml(z,work,counts)
            if not notes:
                info.update(reject='spanner')
            yield info,[list(rows(notes,bottom,counts)),[]]


def shapes(rows,n=16):
    # Match interval strings at constant or scaled duration, ignoring transposition.
    x=[r['x'] for r in rows]
    edges=[(b['bass']-a['bass'],round(b['duration']/a['duration'],4)) for a,b in zip(x,x[1:])]
    return {tuple(edges[i:i+n]) for i in range(len(edges)-n+1)
            if len(set(edges[i:i+n]))>=5}


def main():
    DATA.mkdir(parents=True,exist_ok=True)
    prior=defaultdict(list)
    for r in old():
        prior[r['file']].append(r)
    past=set().union(*(shapes(r) for r in prior.values()))
    seen=[set(),set()]
    all_files=list(gather())
    def priority(item):
        info,pair=item
        return (info['split']=='train',-sum(map(len,pair)),info['file'])
    audit=[]
    kept=[]
    for info,pair in sorted(all_files,key=priority):
        audit.append(info)
        if 'reject' in info:
            continue
        sig=list(map(shapes,pair))
        overlap=[len(s & t)/max(1,len(s)) for s,t in zip(sig,seen)]
        if not pair[0]:
            info.update(reject='no_clean_bass')
        elif sig[0] & past:
            info.update(reject='prior_match')
        elif max(overlap)>=.2:
            info.update(reject='edition_match')
        elif not any(sig) and info['split']!='fresh':
            info.update(reject='too_short')
        else:
            for s,t in zip(sig,seen):
                t.update(s)
            info.update(counts=[Counter(r['label'] for r in a) for a in pair])
            for staff,events in enumerate(pair):
                for r in events:
                    kept.append(dict(file=info['file'],group=info['group'],split=info['split'],
                                     side=('lower','upper')[staff],x=r['x'],label=r['label']))
    raw=b''.join((json.dumps(x,separators=(',',':'))+'\n').encode() for x in kept)
    (DATA/'events.jsonl.gz').write_bytes(gzip.compress(raw,mtime=0))
    (DATA/'index.json').write_text(json.dumps(audit,indent=1)+'\n')
    report=dict(parent=HASH,old=OLD,sha256=extract.digest(raw),files=len(audit),
                decisions=Counter(r.get('reject','kept') for r in audit),summary={})
    for split in ('train','external','fresh'):
        for side in ('lower','upper'):
            items=[x for x in kept if x['split']==split and x['side']==side]
            if not items:
                continue
            report['summary'][split+'_'+side]=dict(files=len({r['file'] for r in items}),
                groups=len({r['group'] for r in items}),attacks=len(items),
                labels=Counter(r['label'] for r in items))
    print(json.dumps(report))
    (HERE/'inventory.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    main()
