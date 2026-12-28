"""Read archived score and contact evidence. Do not read or reconstruct any audio."""
from bisect import bisect_left
from collections import Counter, defaultdict
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE.parent/'microrhythm'), str(HERE.parent/'round059/contacts')]
import french
import observations as midi
import ornament_scan as scan

SOURCES = 'local/micro-data/scan-sources.json'
SCORE = 'local/rhythm/micro-05/score/rows.jsonl'
PINS = {
    SOURCES:'40159efe5a7ca3386e957ff8ab45576276612e2411d64e853bc277972798de70',
    SCORE:'9ba3b0b051e939e5c7225137582ab90f05891cb0c59cb335f86cbfe26619aa8a',
    'pretrain/microrhythm/french.py':'d8036fac45a342972500c18baf65d4a5d8f822ded246cd9b14e06c3847844109',
    'pretrain/microrhythm/ornament_scan.py':'b355702f8ef12eb539e8e5834420b8b928ea163d4dd47618635938a7549ba300',
    'pretrain/round059/contacts/observations.py':'6837cfe4249e1f3c25fd5f5ba25bc210fa004419d9050c0945391c885502a0c3',
    **midi.PINS,
}
PRINT = {f'c{i:02}' for i in range(5,11)}
CONCERTS = {f'c{i:02}' for i in range(1,5)}


@dataclass(frozen=True)
class Host:
    source: str
    movement: str
    quarters: float
    planned: float
    meter: str
    beat: float
    return_seen: int
    mark: int = 0
    other: int = 0


def pace(past):
    return max(.25, min(2.6, median(past[-4:]))) if past else .75


def contour(pitch, start, end, later, step=(1,2)):
    """At least two subsequent nearby contacts. Ignore remote voices."""
    events = [(key,at) for key,at in later if abs(key-pitch)<=max(3,max(step)) and
              start+.04<=at<=end-.04]
    if len(events)<2:
        return 0
    (key,a),(last,b) = events[:2]
    return int(last==pitch and abs(key-pitch) in step and
               .05<=round(a-start,6)<=.24 and .05<=round(b-a,6)<=.24 and
               round(b-start,6)<=.37)


def keyboard():
    rows, counts = [], defaultdict(Counter)
    for (work,player,take), _, cells, notes in midi.read():
        source = f'MIDI{work}'
        count = counts[source]
        times = [on for _,on,_ in notes]
        past = []
        for i,s in sorted(cells.items()):
            count['all'] += 1
            if i-1 not in cells:
                past.clear()
            d = s['written']
            planned = d * pace(past)
            past.append(s['seconds']/d)
            if s['multi']:
                count['changing_harmony'] += 1
                continue
            a,b = midi.us(s['on']),midi.us(s['end'])
            nearby = [(m,t) for m,t,u in notes[bisect_left(times,a):bisect_left(times,b)]
                      if m>=max(48,s['bass']+3) and u-t>=40000]
            if not nearby or nearby[0][1]-a>120000:
                count['no_arrival'] += 1
                continue
            m,t = max((p,on) for p,on in nearby if on-nearby[0][1]<40000)
            y = contour(m,t/1e6,b/1e6,[(p,on/1e6) for p,on in nearby])
            rows.append(Host(source,source,d,planned,s['meter'],s['quarter_offset'],y))
            count['retained'] += 1
    return rows, counts


def scores():
    titles = defaultdict(list)
    for s in map(json.loads,(ROOT/SCORE).open()):
        group,name = s['group'],s['name']
        if group not in PRINT | CONCERTS and not (
                group=='clavecin' and 1<=int(name[:2])<=7):
            continue
        if name.startswith(('c03n06_','c03n07_')):
            continue  # One file covering two musettes.
        titles[name].append(s)
    assert len(titles)==7+24+39, len(titles)
    return titles


def upper(rows):
    voices = sorted([r for r in rows if r['voice']==1],key=lambda r:r['t'])
    assert all(a['t']<b['t'] for a,b in zip(voices,voices[1:]))
    return [(r['t'],max(r['keys']),r) for r in voices]


def usable(line,rows):
    for i,((q,m,r),(u,_,n)) in enumerate(zip(line,line[1:])):
        if r['tie_uncertain'] or r['tied_in'] or any(r['tie_times']) or len(r['keys'])!=1:
            continue
        if abs(u-q-r['d'])>1e-6 or r['beat']>=r['meter_q'] or r['segment']!=n['segment']:
            continue
        if r['code']=='other' or m<51:
            continue
        if any(p['voice']!=1 and q<=p['t']<u and any(abs(k-m)<=3 for k in p['keys'])
               for p in rows):
            continue
        yield i


def mark(r):
    return int(r['code'] in ('short_trill','turn','mordent'))


def printed(titles):
    rows = []
    for name,notes in titles.items():
        if name[:3] not in PRINT:
            continue
        line = upper(notes)
        for i in usable(line,notes):
            r = line[i][2]
            rows.append(Host(name[:3],name,r['d'],0,r['timesig'],r['beat'],mark(r)))
    return rows


def recordings(titles):
    catalog = json.loads((ROOT/SOURCES).read_bytes())

    def cached(k):
        item = catalog[k]
        raw = (ROOT/'local/work'/item['scan']).read_bytes()
        assert sha256(raw).hexdigest()==item['scan_sha256']
        decoded = json.loads(raw)
        assert decoded['sha256']==item['sha256']
        return decoded['events']

    stith = cached('stith-couperin')
    for k in range(1,8):
        a,b = french.STITH[k-1:k+1]
        name, = (n for n in titles if n.startswith(f'{k:02}_'))
        yield 'Stith',name,[p for p in stith if a<=p[0]<b],[-1]
        if k==5:
            yield 'Schroeter',name,cached('schroeter-fcouperin-5'),[0]
    for k in range(1,26):
        if k==17:
            continue
        group,number = (1,k) if k<7 else (2,k-6) if k<12 else (3,k-11) if k<17 else (3,8) if k==18 else (4,k-18)
        prefix = f'c{group:02}n{number:02}_'
        name, = (n for n in titles if n.startswith(prefix))
        # Integer reference pitch is estimated from matched principal notes only.
        yield 'DeLuca'+str(group),name,cached(f'i15_fc{k:02}'),[-1,0,-2]


def acoustic(titles):
    rows = []
    coverage = {}
    for source,name,events,shifts in recordings(titles):
        line = upper(titles[name])
        matched,offset = max(((french.align(line,events,x),x) for x in shifts),
                             key=lambda p: len(p[0]))
        strong = french.align(line,[p for p in events if p[2]>=.5],offset)
        agreed = {i:at for i,(at,w) in matched.items() if i in strong and abs(strong[i][0]-at)<=.015}
        candidates = set(usable(line,titles[name]))
        counts = Counter(total=len(line),eligible=len(candidates),aligned=len(agreed),shift=offset)
        peaks = list(scan.dominant(list(scan.peaks(events))))
        times = [p[0] for p in peaks]
        past = []
        for i,(q,m,s) in enumerate(line[:-1]):
            if i not in agreed or i+1 not in agreed:
                if i in candidates:
                    counts['uncertain_anchor'] += 1
                continue
            a,b = agreed[i],agreed[i+1]
            period = (b-a)/(line[i+1][0]-q)
            prior = pace(past)
            if .25<=period<=2.6:
                past.append(period)
            if i not in candidates:
                continue
            if not (.25<=period<=2.6 and .4<=period/prior<=2.5):
                counts['uncertain_clock'] += 1
                continue
            later = [(key-offset,t) for t,key,w,z in peaks[bisect_left(times,a):bisect_left(times,b)]]
            rows.append(Host(source,name,s['d'],s['d']*prior,s['timesig'],s['beat'],
                             contour(m,a,b,later),mark(s),contour(m,a,b,later,(3,4))))
            counts['retained'] += 1
        assert counts['retained']+counts['uncertain_clock']+counts['uncertain_anchor']==len(candidates)
        coverage[source+'_'+name] = dict(counts)
    return rows,coverage


def verify():
    assert __debug__ and sys.dont_write_bytecode
    for name,value in PINS.items():
        assert sha256((ROOT/name).read_bytes()).hexdigest()==value,name
    for args,want in [([(61,.12),(60,.2)],1), ([(60,.12),(61,.2)],0),
                      ([(61,.025),(60,.2)],0), ([(61,.12),(60,.54)],0),
                      ([(61,.12),(62,.15),(60,.2)],0), ([(64,.12),(60,.2)],0)]:
        assert contour(60,0,.56,args)==want


if __name__=='__main__':
    verify()
    library = scores()
    print('Printed rows',len(printed(library)))
    print('MIDI extraction',keyboard()[1])
