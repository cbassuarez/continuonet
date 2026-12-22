"""Read ACoRD keyboard attacks and keep measured pair spans in seconds.

The third attack bounds the pair. Only bass widths come from written notes.
Upper widths and voice assignments are estimates, never French-style labels.
Sources and terms in player/SOURCES.md and player/ACoRD-LICENSE.txt.
"""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'player'))
import align
from legacy.score import scores

ARCHIVE = '4cb6efca4bb28b596aa97934e41084909b1fd7bb43e2caa0c11f1e9e04dbfe8c'
SPLIT = {1:'train', 2:'train', 3:'train', 4:'dev', 5:'test'}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def bar_map(archive):
    """Quarter offsets count rests and ties. Account for the initial pickup."""
    bars = {}
    with ZipFile(archive) as z:
        for path in sorted(z.namelist()):
            if not path.startswith('ACoRD') or not path.endswith('.musicxml'):
                continue
            work = int(Path(path).stem)
            part = ET.fromstring(z.read(path)).findall('part')[-1]
            start = 0
            bars[work] = []
            for measure in part.findall('measure'):
                if (v := measure.findtext('attributes/divisions')):
                    div = int(v)
                if (t := measure.find('attributes/time')) is not None:
                    meter = 4 * int(t.findtext('beats')) / int(t.findtext('beat-type'))
                notes = measure.findall('note')
                assert all(n.find('grace') is None and n.find('time-modification') is None
                           and n.find('notations/ornaments') is None for n in notes)
                length = sum(int(n.findtext('duration')) for n in notes) / div
                assert length == meter or (start == 0 and measure.get('implicit') == 'yes')
                bars[work].append((start + length - meter, int(measure.get('number')), meter))
                start += length
    return bars


def metric(bars, q):
    origin, number, meter = next(bar for bar in reversed(bars) if bar[0] <= q)
    return number, q-origin, meter


def verified(score, groups, raw):
    indices = {(k,t):i for i,(k,t,_) in enumerate(raw)}
    ids = []
    for e,g in zip(score, groups, strict=True):
        assert e['id'] == g['id']
        ids.append(indices.get((e['b'],g['t'])))
    assert [i for i in ids if i is not None]==sorted({i for i in ids if i is not None})
    times = [raw[i][1] if i is not None else None for i in ids]
    return ids, times


def spans(score, times):
    """A span can interpolate local score position only between actual bass notes."""
    for i,(a,b) in enumerate(zip(times,times[1:])):
        e = score[i]
        if (a is not None and b is not None and e['on']+e['d'] == score[i+1]['on']
                and .16 <= (b-a)/e['d'] <= 2.5):
            yield i, (a, b, e['on'], e['d'])


def exposed(raw, bass):
    """Collapse chords within 45 ms, leave a barrier at an occluded group."""
    groups = []
    for j,(p,t,dur) in enumerate(raw):
        if j in bass or p < 48 or dur < .018:
            continue
        if not groups or t-raw[groups[-1][0]][1] > .045:
            groups.append([])
        groups[-1].append(j)
    held = []
    for group in groups:
        j = max(group, key=lambda i: raw[i][0])
        p,t,_ = raw[j]
        held = [(k,end) for k,end in held if end > t+.035]
        yield None if any(k > p for k,_ in held) else j
        held.extend((raw[i][0],raw[i][1]+raw[i][2]) for i in group)


def extract(take, score, raw, bars, counts):
    work = take['piece']
    base = dict(work=work, player=take['player'], take=take['take'],
                split=SPLIT[work], alignment=take['source'])
    ids, times = verified(score, take['groups'], raw)
    valid = dict(spans(score,times))
    anchors = {i for i in ids if i is not None}

    def row(stream, ix, q, width):
        bar, pos, meter = metric(bars,q)
        keys, on, lengths = map(list,zip(*(raw[i] for i in ix)))
        gaps = [round(v-u,6) for u,v in zip(on,on[1:])]
        # Exclude the target itself and future notes from the tempo predictor.
        periods = [(b-a)/d for a,b,x,d in valid.values() if x+d <= q and b <= on[0]]
        pulse = round(median(periods[-6:]),6) if periods else .7
        return dict(**base, stream=stream, bar=bar, position=pos, score_on=q,
                    accent=pos==0, meter=meter, binary=(meter%width==0),
                    width=width, pulse=pulse, pulse_known=bool(periods),
                    keys=keys, d=keys[1]-keys[0], e=keys[2]-keys[1], indices=ix,
                    on=on, durations=lengths, gaps=gaps, fraction=gaps[0]/sum(gaps))

    # Written stream. A third contiguous, verified bass attack ends each pair.
    for i,(x,y,z) in enumerate(zip(score,score[1:],score[2:])):
        q = x['on']
        width = 2*x['d']
        if width not in (.5,1.) or x['d'] != y['d']:
            continue
        _,pos,meter = metric(bars,q)
        if pos%width or pos+width > meter or y['on']!=q+width/2 or z['on']!=q+width:
            counts['bass_off_grid_or_rest'] += 1
            continue
        ix = ids[i:i+3]
        if None in ix:
            counts['bass_missing_anchor'] += 1
            continue
        if i not in valid or i+1 not in valid:
            counts['bass_implausible_clock'] += 1
            continue
        if any(raw[j][2] < .025 for j in ix):
            counts['bass_short_key'] += 1
            continue
        if any(p <= max(raw[j][0],raw[k][0])+2 and raw[j][1]+.045 < t < raw[k][1]-.045
               for j,k in zip(ix,ix[1:]) for p,t,d in raw[j+1:k]):
            counts['bass_competing_attack'] += 1
            continue
        counts['bass_kept'] += 1
        yield row('bass',ix,q,width)

    # Locate exposed upper endpoints independently of their interior attack.
    # Interpolation is for assigning labels only. Do not use it as a predictor.
    visible = list(exposed(raw, anchors))
    occupied = set()
    for ix in zip(visible,visible[1:],visible[2:]):
        if None in ix or occupied.intersection(ix[:2]):
            counts['upper_occluded_or_overlap'] += 1
            continue
        (p,a,u),(s,b,v),(k,c,_) = (raw[j] for j in ix)
        if not (0 < abs(p-s) <= 4 and 0 < abs(s-k) <= 4 and p!=k):
            counts['upper_repeat_leap_or_return'] += 1
            continue
        if not (.065<=b-a<=1.2 and .065<=c-b<=1.2 and
                -.075<=b-a-u<=.16 and -.075<=c-b-v<=.16):
            counts['upper_spacing_or_release'] += 1
            continue
        ends = []
        for t in (a,c):
            options = [(max(l-t,t-r,0), i, x+w*(t-l)/(r-l))
                       for i,(l,r,x,w) in valid.items() if l-.045<=t<=r+.045]
            if options:
                ends.append(min(options))
        if len(ends)!=2:
            counts['upper_unanchored'] += 1
            continue
        (_,i,start),(_,j,stop) = ends
        if any(h not in valid for h in range(i,j+1)):
            counts['upper_missing_span'] += 1
            continue
        width = min((.5,1.), key=lambda w: abs(stop-start-w))
        q = round(start/width)*width
        if q < 0:
            counts['upper_off_grid'] += 1
            continue
        _,pos,meter = metric(bars,q)
        if (pos%width or pos+width>meter or abs(start-q)>.18*width
                or abs(stop-q-width)>.18*width or abs(stop-start-width)>.2*width):
            counts['upper_off_grid'] += 1
            continue
        if any(score[h]['d'] in (.75,1.5,3.) for h in range(i,j+1)
               if score[h]['on']<q+width and score[h]['on']+score[h]['d']>q):
            counts['upper_dotted_bass'] += 1
            continue
        if min(p,s,k)<max(e['b'] for e in score[i:j+1])+3:
            counts['upper_near_bass'] += 1
            continue
        if not .17 <= (b-a)/(c-a) <= .83:
            counts['upper_extreme_split'] += 1
            continue
        occupied.update(ix[:2])
        counts['upper_kept'] += 1
        yield row('upper',list(ix),q,width)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=ROOT/'local/work')
    parser.add_argument('--out', type=Path, default=ROOT/'local/micro-data')
    args = parser.parse_args()
    archive, alignment = args.source/'acord.zip', args.source/'aligned.json'
    assert digest(archive)==ARCHIVE
    music = scores(archive)
    bars = bar_map(archive)
    midi = align.readzip(archive)[1]
    takes = json.loads(alignment.read_text())
    assert len(midi)==len(takes)==175
    assert {(t['piece'],t['player'],t['take']) for t in takes}==set(midi)
    counts = defaultdict(Counter)
    rows = []
    for take in takes:
        work = take['piece']
        tag = (work,take['player'],take['take'])
        found = list(extract(take,music[work],midi[tag],bars[work],counts[work]))
        claimed = [j for row in found for j in row['indices'][:2]]
        assert len(set(claimed))==len(claimed)
        rows.extend(sorted(found,key=lambda r:r['on'][0]))
    groups = defaultdict(list)
    unique = set()
    for r in rows:
        assert min(r['gaps'])>0 and 0<r['fraction']<1
        assert r['position']%r['width']==0 and r['position']+r['width']<=r['meter']
        tag = (r['work'],r['player'],r['take'])
        slot = (*tag,r['stream'],r['score_on'])
        assert slot not in unique
        unique.add(slot)
        assert [midi[tag][i] for i in r['indices']]==list(
            map(list,zip(r['keys'],r['on'],r['durations'])))
        groups[f"{r['work']:03} {r['stream']} {r['width']}"].append(r)
    summary = {}
    for key,g in sorted(groups.items()):
        summary[key] = dict(rows=len(g), players=len({r['player'] for r in g}),
            takes=len({(r['player'],r['take']) for r in g}),
            positions=len({r['score_on'] for r in g}),
            binary=sum(r['binary'] for r in g),
            step=sum(0<abs(r['d'])<=2 for r in g),
            consecutive_steps=sum(r['d']*r['e']>0 and max(abs(r['d']),abs(r['e']))<=2 for r in g),
            automatic_bass_alignment=sum(r['alignment']=='auto' for r in g),
            player_medians={p:round(median(r['fraction'] for r in g if r['player']==p),6)
                            for p in sorted({r['player'] for r in g})},
            reverse=sum(r['fraction']<.48 for r in g),
            even=sum(.48<=r['fraction']<=.52 for r in g),
            forward=sum(r['fraction']>.52 for r in g))
        print(key,summary[key])
    args.out.mkdir(parents=True,exist_ok=True)
    data = args.out/'pairs.jsonl'
    data.write_text(''.join(json.dumps(r,separators=(',',':'))+'\n' for r in rows))
    report = dict(source='ACoRD CC BY-NC-SA 4.0, see player/SOURCES.md',
        archive=ARCHIVE, alignment=digest(alignment), extractor=digest(Path(__file__)),
        rows=digest(data), takes=len(takes), pairs=len(rows), splits=SPLIT,
        notes=[
            'One row uses three consecutive attacks in a voice. Only the endpoint can be shared. Units are seconds for on, gaps, durations and pulse (per quarter). Width, score_on, meter and position are in quarters.',
            'Bass pairs have written equal values. Upper triples are connected exposed motion with endpoints close to a pair grid, inferred from adjacent bass anchors. Some may be graces, chord edges or other voices.',
            'The alignment field describes the source of the bass anchors only. Every retained bass anchor is a raw key attack. Inferred upper note values have no manual labels.',
            'Binary false means a width that does not tile the bar. Keep the first two eighths of 3/8 outside binary training. Reverse, even and forward use first-gap fractions below .48, within .48 to .52 and above .52.',
            'These are performed divisions of time. Meter, composer, and unequal playing do not identify an intention to play notes inegales. The only written sixteenth examples are in development work 004.',
            'Filter counts start with eligible equal bass values or three consecutive upper clusters. They do not count every beat as an opportunity. Positions and players repeat across takes.'
        ], groups=summary, filtering=counts)
    (args.out/'pair-audit.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    main()
