"""ACoRD key contacts. Keep exact ABA returns separate from longer shakes.
Run pair_scan.py first. Sources and CC BY-NC-SA terms in player/SOURCES.md.

Neither key values nor releases establish a named ornament. These patterns
can include written motions or coinciding voices. In contrast to feather13's
longest slot and strand examples, reserve the existing ACoRD14 chains before
inspecting short gestures. No three-note row borrows a key attack from a pair
or longer chain. The two collections overlap in repertoire and musicians.
"""
from bisect import bisect_right
from collections import Counter, defaultdict
import json
from statistics import median
from pair_scan import ROOT, SPLIT, ARCHIVE, align, scores, digest, verified
import acord14

DATA = ROOT/'local/micro-data'
WORK = ROOT/'local/work'


def triples(raw, excluded, counts):
    """Apply release linkage and reset tests before calling a return isolated."""
    lanes = defaultdict(list)
    for i,(p,t,d) in enumerate(raw):
        if p<48:
            continue
        for w in (1,2):
            lanes[p,p+w].append(i)
            lanes[p-w,p].append(i)
    for (lo,hi), lane in sorted(lanes.items()):
        for n in range(len(lane)-2):
            ix = lane[n:n+3]
            i,j,k = ix
            (p,a,u),(q,b,v),(r,c,h) = [raw[z] for z in ix]
            if p!=r or p==q:
                continue
            if not (.035<=b-a<=.45 and .035<=c-b<=.195 and .082<=c-a<=.44):
                counts['short_rate']+=1
                continue
            if excluded.intersection(ix):
                counts['shared_or_bass']+=1
                continue
            if (n and raw[lane[n-1]][0]==q and a-raw[lane[n-1]][1]<=.32 or
                n+3<len(lane) and raw[lane[n+3]][0]==q and raw[lane[n+3]][1]-c<=.32):
                counts['longer_pattern']+=1
                continue
            if (not acord14._linked(raw[i],raw[j]) or not acord14._linked(raw[j],raw[k])
                or c-a-u<.008 or min(u,v,h)<.02):
                counts['short_release']+=1
                continue
            if any((lo<key<hi and t<c+.02 and t+dur>a-.02) or
                   (lo-2<=key<=hi+2 and a+.027<t<c-.027 and z!=j) or
                   (key>=48 and abs(t-b)<.033 and z!=j)
                   for z,(key,t,dur) in enumerate(raw)):
                counts['short_competing']+=1
                continue
            yield ix


def collect(take,score,raw,pairs,counts):
    w,p,t = take['piece'],take['player'],take['take']
    ids, times = verified(score,take['groups'],raw)
    anchors = [(a,i) for i,a in enumerate(times) if a is not None]
    stamps = [a for a,i in anchors]
    bass = {i for i in ids if i is not None}
    long = acord14._chains(raw,bass)
    excluded = bass | pairs | {i for chain in long for i in chain}
    short = list(triples(raw,excluded,counts))
    used = set()
    for ix in long + sorted(short,key=lambda seq:seq[0]):
        if used.intersection(ix):
            counts['intersection']+=1
            continue
        keys, on, durations = map(list,zip(*(raw[j] for j in ix)))
        at = [bisect_right(stamps,a+.038)-1 for a in on]
        if min(at)<0 or any(k<score[anchors[h][1]]['b']+3 for k,h in zip(keys,at)):
            counts['register']+=1
            continue
        if not any(min(abs(b-s) for s in stamps)>.048 for b in on[1:-1]):
            counts['on_bass']+=1
            continue
        if len(ix)==3 and (len(set(at))!=1 or at[0]+1>=len(stamps) or
                anchors[at[0]+1][1]!=anchors[at[0]][1]+1):
            counts['short_no_single_anchor_span']+=1
            continue
        used.update(ix)
        gaps = [round(v-u,6) for u,v in zip(on,on[1:])]
        yield dict(keys=keys,gaps=gaps,onset=on[0],track=f'acord-{w:03}-{p}-{t}',
                   work=w,player=p,take=t,split=SPLIT[w],indices=ix,on=on,durations=durations,
                   kind='return' if len(ix)==3 else 'alternation',tier='core',up=keys[1]>keys[0],
                   pivot=None,doubled=False,origin='acord',position=anchors[at[0]][1],
                   shared_pair=bool(pairs.intersection(ix)))


def check():
    def run(notes,exclude=()):
        return list(triples(notes,set(exclude),Counter()))
    notes = [(64,.0,.10),(62,.095,.105),(64,.20,.12)]
    assert run(notes)==[[0,1,2]]
    assert not run(notes,{1})
    assert not run(notes+[(62,.33,.21)])
    assert not run([(64,.0,.21),*notes[1:]])  # first key not reset
    assert not run([notes[0],(60,.09,.3),*notes[1:]])  # chord edge
    assert not run([notes[0],(63,.05,.2),*notes[1:]])  # competing interior tone
    assert not run([*notes[:2],(60,.20,.12)])  # scalar motion


def main():
    check()
    archive = WORK/'acord.zip'
    assert digest(archive)==ARCHIVE
    takes = json.loads((WORK/'aligned.json').read_text())
    music = scores(archive)
    midi = align.readzip(archive)[1]
    assert len(midi)==len(takes)==175
    assert {(r['piece'],r['player'],r['take']) for r in takes}==set(midi)
    pair_audit = json.loads((DATA/'pair-audit.json').read_text())
    assert pair_audit['rows']==digest(DATA/'pairs.jsonl')
    assert pair_audit['alignment']==digest(WORK/'aligned.json')
    pairs = defaultdict(set)
    for line in (DATA/'pairs.jsonl').read_text().splitlines():
        r = json.loads(line)
        pairs[r['work'],r['player'],r['take']].update(r['indices'])
    counts = Counter()
    rows = []
    for take in takes:
        w = take['piece']
        tag = w,take['player'],take['take']
        group = list(collect(take,music[w],midi[tag],pairs[tag],counts))
        group.sort(key=lambda r:r['onset'])
        assert all(a['on'][-1]<b['on'][0] for a,b in zip(group,group[1:]))
        for r in group:
            assert all(i==j for i,j in zip(r['keys'],r['keys'][2:]))
            assert 1<=abs(r['keys'][0]-r['keys'][1])<=2
            assert min(r['gaps'])>0
            notes = [midi[tag][i] for i in r['indices']]
            assert notes==list(map(list,zip(r['keys'],r['on'],r['durations'])))
            assert all(acord14._linked(a,b) for a,b in zip(notes,notes[1:]))
        rows.extend(group)
    assert not any(r['shared_pair'] for r in rows if r['kind']=='return')
    path = DATA/'short.jsonl'
    path.write_text(''.join(json.dumps(r,separators=(',',':'))+'\n' for r in rows))
    detail = {}
    for split in ('train','dev','test'):
        for kind in ('return','alternation'):
            g = [r for r in rows if r['split']==split and r['kind']==kind]
            detail[split+' '+kind]=dict(n=len(g),tracks=len({r['track'] for r in g}),
                 players=Counter(r['player'] for r in g),works=Counter(r['work'] for r in g),
                 lengths=Counter(len(r['keys']) for r in g),up=sum(r['up'] for r in g),
                 positions=len({(r['work'],r['position']) for r in g}),
                 shared_pair=sum(r['shared_pair'] for r in g))
            if kind=='return':
                for label,subset in [('all',g),('both_under_195ms',[r for r in g if max(r['gaps'])<=.195])]:
                    detail[split+' '+kind][label]=dict(n=len(subset),
                        long_first=sum(r['gaps'][0]>r['gaps'][1] for r in subset),
                        median_first_fraction=median(r['gaps'][0]/sum(r['gaps']) for r in subset))
    print(detail,counts)
    audit = dict(rows=digest(path),archive=ARCHIVE,pairs=digest(DATA/'pairs.jsonl'),
                 script=digest(ROOT/'pretrain/microrhythm/short_scan.py'),takes=len(takes),
                 alignment=pair_audit['alignment'],long_detector=digest(ROOT/'player/acord14.py'),
                 notes=[
                     'ACoRD CC BY-NC-SA 4.0. See player/SOURCES.md. Original MIDI onsets and key-down lengths in seconds, no hand or historical sign annotations.',
                     'Position is the zero-based score bass slot at the first attack, allowing 38 ms of anticipation. At least one interior attack must be over 48 ms from every verified bass onset.',
                     'Long rows reuse acord14._chains. Returns require one verified bass slot and no attack shared with pair_scan or longer chains. Longer rows flag any overlap with pairs.',
                     'Short gaps have a 35 ms floor and a 440 ms total cap. The middle key must return within 195 ms. A stricter symmetric upper bound is reported as a sensitivity check.',
                     'Step, release, register, anchor and overlap filters reject real gestures along with false positives. Counts of rejections are candidate windows and can overlap. Player repetition and one dominant work limit transfer.'
                 ],
                 exclusions=counts,detail=detail)
    (DATA/'short-audit.json').write_text(json.dumps(audit,indent=2)+'\n')


if __name__=='__main__':
    main()
