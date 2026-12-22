"""MR05. Observed keyboard movement in equal written bass durations, no fitting.

Run with .venv/bin/python -B pretrain/microrhythm/placement_performance.py.
All local archive and MR01/03/04 inputs are read only.
"""
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean
from zipfile import ZipFile
import json
import math
import xml.etree.ElementTree as ET

from pair_scan import ROOT, ARCHIVE, SPLIT, align, scores, digest, bar_map, metric, verified, spans
import corpus

LOCAL = ROOT/'local'
WORK = LOCAL/'work'
RHYTHM = LOCAL/'rhythm'
OUT = RHYTHM/'micro-05/performance'
ZIP = WORK/'acord.zip'
ALIGNED = WORK/'aligned.json'
PAIRS = LOCAL/'micro-data/pairs.jsonl'
GRACES = RHYTHM/'micro-04/midi/exposures.jsonl'
RETURNS = RHYTHM/'micro-03/midi/neighbors.jsonl'
FLAGS = ('downbeat','pulse','marked','sixth','seventh','multi','four_three','departure','arrival')
LABELS = ('compact','opening','clash','mobile','held')
KEYS = ('work','player','take')


def read(path):
    return json.loads(path.read_text())


def rows(path):
    with path.open() as f:
        for line in f:
            yield json.loads(line)


def write(name,x):
    (OUT/name).write_text(json.dumps(x,indent=1,allow_nan=False)+'\n')


def source_check():
    actual = {str(p.relative_to(ROOT)):digest(p) for p in
              (ZIP,ALIGNED,PAIRS,GRACES,RETURNS,Path(__file__).resolve(),
               Path(__file__).with_name('pair_scan.py'), ROOT/'player/corpus.py',
               ROOT/'player/legacy/score.py', ROOT/'player/align.py')}
    assert digest(ZIP)==ARCHIVE
    for src,path in [(PAIRS,LOCAL/'micro-data/pair-audit.json'),
                     (GRACES,GRACES.with_name('audit.json')),
                     (RETURNS,RETURNS.with_name('audit.json'))]:
        audit = read(path)
        assert audit['archive']==ARCHIVE and audit['alignment']==digest(ALIGNED)
        assert digest(src)==(audit['hashes']['exposures'] if src==GRACES else audit['rows'])
    return actual


def signatures():
    """A duration of four quarter notes does not distinguish 2/2 from 4/4."""
    meters,detail = {},{}
    with ZipFile(ZIP) as archive:
        for name in sorted(archive.namelist()):
            if not name.startswith('ACoRD') or not name.endswith('.musicxml'):
                continue
            w = int(Path(name).stem)
            root = ET.fromstring(archive.read(name))
            names = {p.get('id'):p.findtext('part-name') for p in root.findall('part-list/score-part')}
            parts = root.findall('part')
            bass = parts[-1]
            assert all(c.findtext('sign')=='F' and c.findtext('line')=='4'
                       for c in bass.findall('.//clef'))
            assert bass.findall('.//figured-bass')
            assert all(not p.findall('.//figured-bass') for p in parts[:-1])
            info = detail[w] = dict(parts=names,bass_id=bass.get('id'),
                                    clef='F4',figures=len(bass.findall('.//figured-bass')),changes=[])
            for m in bass.findall('measure'):
                bar = int(m.get('number'))
                time = m.find('attributes/time')
                if time is not None:
                    n,d = int(time.findtext('beats')),int(time.findtext('beat-type'))
                    info['changes'].append(dict(bar=bar,n=n,d=d,hidden=time.get('print-object')=='no',
                                                pickup=m.get('implicit')=='yes'))
                meters[w,bar] = (n,d)
    assert meters[1,0]==(2,2) and meters[1,16]==(2,4)
    assert [meters[w,1] for w in range(2,6)]==[(2,2),(3,8),(4,4),(2,4)]
    return meters,detail


def make_cells(takes,music,midi,meters,details):
    bars = bar_map(ZIP)
    assert metric(bars[1],0)==(0,2.,4.)
    lookup = {}
    excluded = Counter()
    for take in takes:
        w,p,t = tag = tuple(take[k] for k in ('piece','player','take'))
        score,raw = music[w],midi[tag]
        ids,times = verified(score,take['groups'],raw)
        valid = dict(spans(score,times))
        excluded[w] += len(score)-len(valid)
        for i,(a,b,q,duration) in valid.items():
            e = score[i]
            bar,offset,length = metric(bars[w],q)
            n,d = meters[w,bar]
            assert bar==e['m'] and n*4/d==length
            digits = [[j for j,mod in rawfig] for rawfig,_ in e['figs']]
            four_three = any(4 in x and 3 in y and 4 not in y for x,y in zip(digits,digits[1:]))
            # Track only the published figures. An interpreted implied third
            # or sixth is not a written marker of an inversion.
            flags = dict(downbeat=offset==0,pulse=offset%(4/d)==0,
                         marked=bool(digits),sixth=digits==[[6]],
                         seventh=any(7 in x for x in digits),multi=bool(e['multi']),
                         four_three=four_three,departure=e['do'] in (5,-7),arrival=e['di'] in (5,-7))
            lookup[tag,i] = dict(work=w,split=SPLIT[w],player=p,take=t,source=take['source'],
                position=i,score_id=e['id'],bar=bar,meter=f'{n}/{d}',quarter_offset=offset,
                written=duration,seconds=round(b-a,6),bass=e['b'],bass_motion=e['do'],
                figures=e['figs'],anchors=[ids[i],ids[i+1]],on=a,end=b,
                **flags,hosts=0,ambiguous=0,rejected=0,events=[])
    for w in details:
        details[w].update(notes=len(music[w]),excluded=excluded[w],
                          anchored=sum(k[0][0]==w for k in lookup))
    return lookup


def classify(x,grace,pair,span):
    """Return flags per event. Broad mobile is a sensitivity analysis."""
    typ = x['kind']
    if typ in ('ambiguous','prefix'):
        span['ambiguous'] += 1
        return None
    if typ=='none':
        return None
    pair_overlap = bool(pair.intersection(x['indices']))
    early = -.075 <= min(x['on'])-span['on'] <= .140
    labels = []
    if grace:
        if typ=='crush':
            if x['mode']=='held':
                labels.append('held')
            elif early and not pair_overlap:
                labels.append('clash')
        elif not pair_overlap:
            labels.append('mobile')
            # The final contact must substantially outlast the approach.
            if (typ=='single' and x['strict'] and x['durations'][-1]>=.130 and
                    x['durations'][-1]>=1.5*x['durations'][0]):
                labels.append('compact')
    elif not pair_overlap:
        assert x['eligible'] and typ in ('return','shake')
        labels.append('mobile')
        if (x['strict'] and max(x['gaps'])<=.185 and
                x['off'][-1]-x['on'][-1]>=.085 and x['on'][-1]<span['end']-.038):
            labels.append('compact')
    if 'compact' in labels and early:
        labels.append('opening')
    if not labels:
        span['rejected'] += 1
    return dict(kind=typ,mode=x.get('mode'),indices=x['indices'],keys=x['keys'],
                on=x['on'],off=x['off'],labels=labels,pair_overlap=pair_overlap,
                early=early,figure_index=x['figure_index'])


def link(lookup,midi):
    pairs = defaultdict(set)
    for r in rows(PAIRS):
        if r['stream']=='upper':
            pairs[tuple(r[k] for k in KEYS)].update(r['indices'])
    counts = Counter()
    for path in (GRACES,RETURNS):
        grace = path==GRACES
        for x in rows(path):
            tag = tuple(x[k] for k in KEYS)
            cell = lookup.get((tag,x['position']))
            counts['input_'+x['kind']] += 1
            if cell is None:
                assert not grace
                counts['outside_linked_span']+=1
                continue
            assert (x['split'],x['bass'],x['score_id'])==(cell['split'],cell['bass'],cell['score_id'])
            assert x['alignment']==cell['source']
            if grace:
                cell['hosts']+=1
                assert cell['anchors']==[x['anchor_index'],x['next_anchor_index']]
            else:
                assert cell['anchors'][0]==x['bass_anchor']['index']
            for j,k,t,u in zip(x['indices'],x['keys'],x['on'],x['off'],strict=True):
                p,a,d = midi[tag][j]
                assert (p,a,round(a+d,6))==(k,t,u) and k>=48
            event = classify(x,grace,pairs[tag],cell)
            if event:
                cell['events'].append(event)
    for cell in lookup.values():
        for key in LABELS:
            cell[key] = any(key in event['labels'] for event in cell['events'])
        # Clean sensitivity discards uncertain negative labels instead of
        # interpreting a disputed or unconfirmed gesture as plain.
        cell['clean'] = cell['compact'] or not (cell['events'] or cell['ambiguous'])
        counts['pair_overlap'] += sum(e['pair_overlap'] for e in cell['events'])
    return counts


def compare(data,feature,label,tempo=False,metric_control=False):
    """Within the same take, meter and exact written bass duration only.

    Give a binary ordering half-credit on ties, including strata with
    only one feature value. Matched rates separately require both values.
    """
    groups = defaultdict(lambda:[0,0,0,0])
    positions = [set(),set()]
    for c in data:
        key = (c['player'],c['take'],c['meter'],c['written'])
        if metric_control:
            key += (c['downbeat'],)
        if tempo:
            key += (math.floor(3*math.log2(c['seconds'])),)
        g = int(c[feature])
        groups[key][g*2+int(c[label])] += 1
        positions[g].add(c['position'])
    players = defaultdict(Counter)
    for key,(a,b,c,d) in groups.items():
        # a, b are negative/positive in reference group. c, d in highlighted.
        n,m = a+b,c+d
        z = players[key[0]]
        z.update(n=n,m=m,b=b,d=d,wins=d*a,losses=b*c,ties=a*b+c*d)
        if n and m:
            w = min(n,m)
            z.update(shared=1,n0=n,n1=m,p0=b,p1=d,mass=w,r0=w*b/n,r1=w*d/m)
    total = sum(players.values(),Counter())
    per = []
    for player,v in sorted(players.items()):
        p = v['wins']+v['losses']+v['ties']
        per.append(dict(player=player,n_pairs=p,untied=v['wins']+v['losses'],
            concordance=(v['wins']+.5*v['ties'])/p if p else None,
            reference=v['r0']/v['mass'] if v['mass'] else None,
            highlighted=v['r1']/v['mass'] if v['mass'] else None))
    def avg(k):
        numbers = [z[k] for z in per if z[k] is not None]
        return mean(numbers) if numbers else None
    def side(x,y):
        return dict(detected=total[x],cells=total[y])
    low,high = avg('reference'),avg('highlighted')
    return dict(reference=side('b','n'),highlighted=side('d','m'),
        n_positions=list(map(len,positions)),matched_reference=side('p0','n0'),
        matched_highlighted=side('p1','n1'),common_groups=total['shared'],
        paired_players=sum(z['n_pairs']>0 for z in per),
        informative_players=sum(z['untied']>0 for z in per),
        wins=total['wins'],losses=total['losses'],ties=total['ties'],
        concordance=avg('concordance'),reference_rate=low,highlighted_rate=high,
        difference_pp=100*(high-low) if high is not None else None,players=per)


def describe(rows):
    return dict(total=len(rows),distinct_positions=len({c['position'] for c in rows}),
        with_hosts=sum(bool(c['hosts']) for c in rows),host_attacks=sum(c['hosts'] for c in rows),
        ambiguous=sum(bool(c['ambiguous']) for c in rows),
        detected={k:sum(c[k] for c in rows) for k in LABELS},
        event_types=Counter(e['kind'] for c in rows for e in c['events'] if 'compact' in e['labels']),
        players=Counter(c['player'] for c in rows if c['compact']))


def analyze(cells):
    result = {}
    for w in sorted(SPLIT):
        data = [c for c in cells if c['work']==w]
        single = [c for c in data if not c['multi']]
        panels = dict(primary=(single,'compact'),opening=(single,'opening'),
            host_conditional=([c for c in single if c['hosts']],'compact'),
            manual=([c for c in single if c['source']!='auto'],'compact'),
            clean=([c for c in single if c['clean']],'compact'),
            performed_duration=(single,'compact'),bar_matched=(single,'compact'),clash=(single,'clash'),
            held=(single,'held'),all_figures=(data,'mobile'))
        out = result[w] = dict(split=SPLIT[w],all=describe(data),single=describe(single),
            four_three_to_fifth=describe([c for c in data if c['four_three'] and c['departure']]),
            four_three=describe([c for c in data if c['four_three']]),panels={})
        for name,(subset,target) in panels.items():
            features = FLAGS if name=='all_figures' else [k for k in FLAGS if k not in ('multi','four_three')]
            if name=='bar_matched':
                features.remove('downbeat')
            out['panels'][name] = {k:compare(subset,k,target,name=='performed_duration',name=='bar_matched') for k in features}
    return result


def resolution_audit(cells,midi,music,takes):
    """Trace physical key connections separately from the ornament screen."""
    excluded = {}
    for t in takes:
        tag = w,p,u = tuple(t[k] for k in ('piece','player','take'))
        excluded[tag] = set(verified(music[w],t['groups'],midi[tag])[0])
    rows = []
    for (tag,i),c in cells.items():
        if not (c['four_three'] and c['departure']):
            continue
        w,p,u = tag
        score = music[w][i]
        bass = c['bass']
        k = next(k for k,(x,y) in enumerate(zip(score['figs'],score['figs'][1:]))
                 if 4 in dict(x[0]) and 3 in dict(y[0]) and 4 not in dict(y[0]))
        assert corpus.interval(score,4,dict(score['figs'][k][0])[4])==(bass+5)%12
        assert corpus.interval(score,3,dict(score['figs'][k+1][0])[3])==(bass+4)%12
        a,b = c['on'],c['end']
        boundary = a+(b-a)*score['parts'][k+1]['off']/score['d']
        upper = [(j,m,t,round(t+d,6)) for j,(m,t,d) in enumerate(midi[tag])
                 if j not in excluded[tag] and m>=max(48,bass+3)
                 and d>=.065 and t+d>=a-.150 and t<=b+.180]
        def chains(t,step,target=5):
            # Same register, close to the target boundary, key release
            # near the following attack. Preserve every candidate.
            return [(x,y) for x in upper for y in upper
                    if (x[1]-bass)%12==target-step and x[1]+step==y[1]
                    and x[2]<=t-.070 and abs(x[3]-t)<=.180
                    and abs(y[2]-t)<=.150 and y[2]>x[2]
                    and -.090<=y[2]-x[3]<=.160]
        resolution = chains(boundary,-1,4)
        up,down = chains(b,1),chains(b,-2)
        rows.append(dict(work=w,player=p,take=u,position=i,bass=bass,bass_motion=c['bass_motion'],
             anchors=c['anchors'],on=a,end=b,estimated_resolution=round(boundary,6),
             four_to_three=resolution,up_semitone=up,down_tone=down,
             same_held_third=any(x[1][0]==y[0][0] for x in resolution for y in up),
             both=bool(up and down),mobile=c['mobile']))
    detail = {}
    for w in sorted({x['work'] for x in rows}):
        g = [x for x in rows if x['work']==w]
        counts = {k:sum(bool(x[k]) for x in g) for k in
                  ('four_to_three','up_semitone','down_tone','same_held_third','both','mobile')}
        detail[w] = dict(n=len(g),**counts)
    print('Physical connections',detail)
    return dict(by_work=detail,rows=rows)


def main():
    hashes = source_check()
    meters,meta = signatures()
    takes = read(ALIGNED)
    midi = align.readzip(ZIP)[1]
    assert len(takes)==len(midi)==175
    assert {(x['piece'],x['player'],x['take']) for x in takes}==set(midi)
    music = {w:corpus.prepare(s,corpus.SIG[w]) for w,s in scores(ZIP).items()}
    cells = make_cells(takes,music,midi,meters,meta)
    counts = link(cells,midi)
    data = list(cells.values())
    OUT.mkdir(exist_ok=True,parents=True)
    target = OUT/'cells.jsonl'
    with target.open('w') as output:
        for row in data:
            output.write(json.dumps(row,separators=(',',':'))+'\n')
    write('audit.json',dict(sha256=hashes,cells_sha256=digest(target),metadata=meta,counts=counts))
    write('four-three.json',resolution_audit(cells,midi,music,takes))
    results = analyze(data)
    write('contrasts.json',results)
    for w,v in results.items():
        print(w,v['single'],v['four_three_to_fifth'])
    for panel in ('primary','opening','manual','host_conditional','clean','performed_duration','clash','all_figures'):
        print(panel)
        for feature in results[1]['panels'][panel]:
            samples = [results[w]['panels'][panel][feature] for w in sorted(results)]
            print(feature,[('%.3f'%q['concordance'] if q['concordance'] is not None else '-',
               q['wins'],q['losses'],round(q['difference_pp'],3) if q['difference_pp'] is not None else '-')
               for q in samples])


if __name__=='__main__':
    main()
