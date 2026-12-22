"""Frozen score-transfer checks. Keep exact verticals with the private feature files."""
import argparse
from bisect import bisect_right
from collections import Counter, defaultdict
from hashlib import sha256
import json
import math
from pathlib import Path
from statistics import fmean
from zipfile import ZipFile

from cadence_sources import OUT, OLD, PPQ, ROOT, mi
from cadence_source_crim import read as read_mei
from cadence_source_dowland import observe as read_dowland
from steps import HERE, contexts, distribution, label

FILES = ('rows','other','crim','peri','dowland','tonal','tonal-dev','tonal-unmarked','thirds')


def check_links(r):
    a,b = r['bass']
    assert a!=b and min(r['dur'])>0
    for (x,y), path, times, attack, cont, direct in zip(
            r['upper'],r['path'],r['offsets'],r['upper_attack'],r['continuous'],r['direct'],strict=True):
        assert x>=a and y>=b and path[0]==x and path[-1]==y
        assert len(path)==len(times) and times[0]==0 and times[-1]==r['dur'][0]
        assert all(i<j for i,j in zip(times,times[1:]))
        assert direct == (cont and len(path)==2)
        if not attack[1]:
            assert path[-1]==path[-2]


def check_fifth(r):
    b = r['bass'][1]
    assert (b-r['global_key'])%12==7 or (b-r['local_key'])%12==7
    assert r['primary_fifth']==((b-r['global_key'])%12==7)
    assert r['local_fifth']==((b-r['local_key'])%12==7)
    assert b%12 == r['root'] and abs(r['t']+r['dur'][0]-r['arrival']) < 1.e-7
    if 'third' in r:
        pcs = {x%12 for x in r['written_intervals']}
        expected = 'both' if {3,4}<=pcs else 'm' if 3 in pcs else 'M' if 4 in pcs else None
        assert expected==r['third']
        assert (r['quality']==expected)==(r['evidence']=='confirmed')


def transfer(rows, model):
    by = defaultdict(lambda:defaultdict(list))
    for r in rows:
        a,b = r['bass']
        for (x,y), cont in zip(r['upper'],r['continuous'],strict=True):
            if not cont or x<=a or y<=b:
                continue
            keys = contexts(a,b,x,*r['dur'])
            loss = [-math.log(distribution(keys,model,k)[label(y-x)]) for k in ('direction','interval',None)]
            by['all'][r['work']].append(loss)
            if abs(a-b)==1:
                by['semitones'][r['work']].append(loss)
                if a-b==1 and r['bass_steps']==-1 and (x-a)%12==9:
                    by['descending_sixth'][r['work']].append(loss)
    result = {}
    for key, groups in by.items():
        means = [[fmean(x) for x in zip(*data)] for data in groups.values()]
        result[key] = dict(works=len(groups), voices=sum(map(len,groups.values())),
                           work_nats=[round(fmean(x),6) for x in zip(*means)],
                           worse_than_interval=sum(v[2]>v[1] for v in means))
    return result


def vertical(r, bass, parts):
    """At the arrival, include even voices silent at the earlier bass attack."""
    t = round((r['t']+r['dur'][0])*PPQ)
    low = r['bass'][1]
    j = bisect_right(bass,t,key=lambda n:n.on)-1
    assert bass[j].midi == low and bass[j].on == t
    active = [n for notes in parts.values() for n in notes if n.on<=t<n.end]
    pcs = {(n.midi-low)%12 for n in active}
    quality = 'mixed' if {3,4}<=pcs else 'm' if 3 in pcs else 'M' if 4 in pcs else 'none'
    clean = pcs == ({0,3,7} if quality=='m' else {0,4,7})
    # Time to the first subsequent onset or release in any written part.
    stop = min([bass[j].end, *(n.end for n in active),
                *(n.on for ns in parts.values() for n in ns if n.on>t)])
    # A rest in the bass must not be equated with a break in the music.
    end = bass[j].end
    others = [n for ns in parts.values() for n in ns]
    next_attack = min((n.on for n in [*others, *bass] if n.on>=end),default=end)
    gap = 0 if any(n.on<end<n.end for n in others) else (next_attack-end)/PPQ
    return dict(source=r['source'], composer=r['composer'], work=r['work'], measure=r['measure'],
                beat=r['beat'], bass=r['bass'], after=r['after'], duration=r['dur'][1],
                offset=t/PPQ, quality=quality, complete=clean, stable=(stop-t)/PPQ,
                upper=sorted(n.midi for n in active), all_rest=gap)


def strict(rows, family, args):
    """Distinguish a minor third in the score from a fifth-related phrase ending."""
    wanted = defaultdict(list)
    for row in rows:
        if mi(row):
            wanted[row['source']].append(row)
    finals = defaultdict(list)
    sightings = []
    if family=='crim':
        ledger = json.loads((ROOT/'player/REENTRY-CREDITS.json').read_bytes())['scores']
        with ZipFile(args.archive) as z:
            for key, entry in sorted(ledger.items()):
                if key.startswith('crim/'):
                    bass, parts, _ = read_mei(z.read(entry['file']),entry)
                    finals['crim/'+entry['group']].append(bass[-1].midi%12)
                    for row in wanted[entry['file']]:
                        sightings.append(vertical(row,bass,parts))
    elif family=='dowland':
        def collect(info,bass,parts):
            name=info['source']
            if name.endswith('.3'):
                finals[name.rsplit('.',1)[0]].append(bass[-1].midi%12)
            for row in wanted[name]:
                sightings.append(vertical(row,bass,parts))
        list(read_dowland(args.dowland or args.data/'dowland.zip',{},collect))
    assert len(sightings)==sum(map(len,wanted.values()))
    for s in sightings:
        key=s['work'] if family=='crim' else s['source'].rsplit('.',1)[0]
        ends=finals[key]
        s['final_pitch_classes']=sorted(set(ends))
        s['movements']=len(ends)
        agree = (len(ends)>=3 if family=='crim' else True) and len(set(ends))==1
        s['fifth_proxy'] = agree and (s['bass'][1]-ends[0])%12==7
    counts = {}
    cases = {'all':sightings,
             'full_triad':[s for s in sightings if s['complete']],
             'full_fifth_proxy':[s for s in sightings if s['complete'] and s['fifth_proxy']],
             'full_fifth_before_gap':[s for s in sightings if s['complete'] and s['fifth_proxy']
                                      and s['after']=='rest'],
             'full_fifth_before_general_rest':[s for s in sightings if s['complete'] and s['fifth_proxy']
                                                 and s['all_rest']>0]}
    if family=='crim':
        gloria, = [s for s in cases['full_fifth_before_general_rest']
                   if s['source']=='CRIM_Mass_0012_2.mei' and s['measure']=='115']
        assert gloria['upper']==[64,69,72] and gloria['bass']==[58,57]
        assert gloria['stable']==4 and gloria['all_rest']==2
    for name, group in cases.items():
        counts[name] = dict(counts=Counter(s['quality'] for s in group), works=len({s['work'] for s in group}))
    return counts,sightings


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data',type=Path,default=OUT)
    p.add_argument('--archive',type=Path,default=OLD/'round-009/sources/mei4.zip')
    p.add_argument('--dowland',type=Path,help='path to the pinned MusicXML ZIP if outside --data')
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    weights=(HERE/'steps.json').read_bytes()
    model=json.loads(weights)
    folds=json.loads((HERE/'work-splits.json').read_bytes())
    hashes=json.loads((HERE/'step-checks.json').read_bytes())['inputs']
    hashes.update(json.loads((HERE/'fifth-checks.json').read_bytes())['sources'])
    hashes['thirds.jsonl']=json.loads((HERE/'third-checks.json').read_bytes())['sha256']
    report=dict(steps_sha256=sha256(weights).hexdigest(), nats_order=['direction','interval',model['selected']],
                data={}, transfer={}, direct_mi={})
    for name in FILES:
        path=args.data/(name+'.jsonl')
        digest=sha256(path.read_bytes()).hexdigest()
        if path.name in hashes and hashes[path.name]!=digest:
            raise ValueError(f'{name} differs from the fitted study')
        seen=set()
        rs=[]
        with path.open() as f:
            for row in map(json.loads,f):
                key = row['corpus'],row['source'],row['t']
                assert key not in seen
                seen.add(key)
                if 'upper' in row:
                    check_links(row)
                else:
                    check_fifth(row)
                if name in ('crim','peri','dowland'):
                    assert row['work'] not in folds
                    rs.append(row)
        report['data'][name] = dict(windows=len(seen),sha256=digest)
        if rs:
            report['transfer'][name] = transfer(rs,model)
        if name in ('crim','dowland'):
            counts, sightings = strict(rs,name,args)
            report['direct_mi'][name] = counts
            # Detailed score observations stay beside the corresponding private inputs.
            (args.data/(name+'-verticals.json')).write_text(json.dumps(sightings,indent=1,ensure_ascii=False)+'\n')
    args.out.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps(report['transfer'],indent=1))
    print(report['direct_mi'])


if __name__=='__main__':
    main()
