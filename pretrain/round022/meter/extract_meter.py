"""Exact-time, score-only meter study from the credited local DCML keyboard archives."""
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import groupby
from pathlib import Path
from zipfile import ZipFile
import argparse
import json
import sys
import numpy as np
import meter22

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / 'local/round022/meter'
sys.path.insert(0,str(ROOT/'pretrain/specials/divisions'))
from keyboard import archives, ticks, PPQ, segments, table, dcml_split

BASE = ('bass_duration','duration_log','short','long','bass','bass_motion','same_bass',
        'previous_duration','next_duration','first_or_gap','last_or_gap','bar_quarters')
ACC = ('downbeat',)
METER = ('compound','triple','duple','quadruple','pulse_quarters','pulse_number',
         'pulse_edge','subdivision','offgrid','secondary','duration_in_pulses','pulse_crossing')
END = ('preparation','approach','arrival','remaining_quarters','inside','stop','return','repeat_or_exit')
FEATURES = BASE + ACC + METER + END


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def save(path,data):
    path.write_text(json.dumps(data,sort_keys=True,indent=2,allow_nan=False)+'\n')


def notes(rows, count, start):
    """Join lower-staff ties, preserve upper attacks, quarantine unclear tie fragments."""
    events, active, uncertain = [], {}, []
    for r in rows:
        if r.get('gracenote') or r.get('grace_note'):
            count['grace'] += 1
            continue
        t = start[int(r['mc'])] + ticks(r['mc_onset'],4)
        end = t + ticks(r['duration'],4)
        if t == end:
            count['zero'] += 1
            continue
        key = int(r['staff']), int(r['voice']), int(r['midi'])
        if r['tied'] in ('0','-1'):
            previous = active.pop((t,key),None)
            if not previous:
                uncertain.append((t,end))
                continue
            onset,r0 = previous
        else:
            onset,r0 = t,r
        if r['tied'] in ('1','0'):
            if (end,key) in active:
                uncertain.append((onset,end))
            else:
                active[end,key] = onset,r0
        else:
            events.append((onset,end,key[2],key[0],r0))
    uncertain.extend((a,b) for (b,_),(a,_) in active.items())
    count['unclear_fragments'] += len(uncertain)
    return sorted(events,key=lambda x:x[0]),uncertain


def lower(events, unclear, count):
    """Exactly one lowest pitch, freshly struck on lower staff, retained throughout the note."""
    live = []
    onsets = [n[0] for n in events]
    for t,bundle in groupby(events, key=lambda n:n[0]):
        now = list(bundle)
        live = [n for n in live if n[1] > t] + now
        bottom = min(n[2] for n in live)
        at_bottom = [n for n in live if n[2] == bottom]
        if len(at_bottom)!=1 or at_bottom[0][0]!=t or at_bottom[0][3]!=2:
            count['no_fresh_unique_lower'] += 1
            continue
        event = at_bottom[0]
        off = event[1]
        if any(n[2]<=bottom for n in events[bisect_right(onsets,t):bisect_left(onsets,off)]):
            count['replaced_bass'] += 1
            continue
        if any(b>t and a<off for a,b in unclear):
            count['ambiguous_ties'] += 1
            continue
        yield event


def terminal(bar):
    nexts = bar['next_mc']
    repeat = any(0 < i <= int(bar['mc']) for i in nexts)
    if repeat:
        return 'repeat_or_exit' if -1 in nexts else 'return'
    return 'stop' if nexts == [-1] else None


def build(z,work,count):
    prefix=z.namelist()[0]
    raw,bars,harm = [table(z,f'{prefix}{kind}/{work}.{kind}.tsv')
                     for kind in ('notes','measures','harmonies')]
    if {n['staff'] for n in raw} != {'1','2'}:
        count['not_two_staves'] += 1
        return
    groups = dict(segments(bars))
    start,ends,right = {},{},{}
    t = 0
    for bar in bars:
        mc = int(bar['mc'])
        start[mc] = t
        t += ticks(bar['act_dur'],4)
        ends[groups[mc]],right[groups[mc]] = t,bar
    times = defaultdict(list)
    for h in harm:
        if not h.get('mc_onset'):
            continue
        times[start[int(h['mc'])]+ticks(h['mc_onset'],4)].append(h.get('cadence',''))
    events,uncertain=notes(raw,count,start)
    upper = sorted({n[0] for n in events if n[3]==1})
    sections=defaultdict(list)
    last_bass={}
    for on,off,_,staff,r in events:
        if staff==2:
            group = groups[int(r['mc'])]
            last_bass[group]=max(last_bass.get(group,0),on)
    for event in lower(events,uncertain,count):
        on,off,m,_,r = event
        group = groups[int(r['mc'])]
        if off>ends[group]:
            count['across_section'] += 1
            continue
        sections[group].append(event)
    for group, section in sections.items():
        close = terminal(right[group])
        goals = {}
        for i,(on,off,_,_,r) in enumerate(section):
            if len(times[on])==1 and times[on][0] in ('HC','PAC','IAC'):
                goals[i]='inside'
            # A later bass onset that failed the extraction invalidates this structural goal.
            if close and i==len(section)-1 and on==last_bass[group] and off<=ends[group]:
                goals[i]=close
        for i,(on,off,m,_,r) in enumerate(section):
            previous=section[i-1] if i and section[i-1][1]==on else None
            nxt=section[i+1] if i+1<len(section) and section[i+1][0]==off else None
            goal=None
            for j in range(i,min(i+3,len(section))):
                if j>i and section[j-1][1]!=section[j][0]:
                    break
                if j in goals:
                    goal=j
                    break
            # An upper note at either endpoint does not count. Simultaneous keys count once.
            moving = bisect_left(upper,off)>bisect_right(upper,on)
            sig = r['timesig']
            n,d=map(int,sig.split('/'))
            offset = ticks(r['mn_onset'],4) / PPQ
            place = meter22.pulse(n,d,offset)
            width = place['pulse_q']
            level = place['strength']
            dur = (off-on)/PPQ
            base = [dur,np.log2(dur),dur<.5,dur>=2,m,abs(previous[2]-m) if previous else 0,
                    bool(previous and previous[2]==m),
                    (previous[1]-previous[0])/PPQ if previous else 0,
                    (nxt[1]-nxt[0])/PPQ if nxt else 0,previous is None,nxt is None,place['bar_q']]
            meter = [place['group'].startswith('compound'),place['pulses']==3,place['pulses']==2,
                     place['pulses']==4,width,place['pulse'],level in ('downbeat','pulse','secondary'),
                     level=='subdivision',level=='offgrid',level=='secondary',dur/width,
                     place['fraction']+dur/width>1.000001]
            steps = None if goal is None else goal-i
            end = [steps==2,steps==1,steps==0,(section[goal][0]-on)/PPQ if goal is not None else 0,
                   *(goals.get(goal)==k for k in END[-4:])]
            values = base+[place['accent']]+meter+end
            assert len(values)==len(FEATURES)
            yield values,moving,sig,goals.get(goal,'none'),steps if steps is not None else -1


def extract(split):
    rows=[]
    ledger,groups_seen={},set()
    for name,meta in archives():
        base = ROOT/'local/specials/left' if name in ('bach_en_fr_suites','wf_bach_sonatas') else ROOT/'local/pretrain/round-009/sources'
        file=base/meta['file']
        assert digest(file)==meta['sha256']
        count=Counter()
        with ZipFile(file) as z:
            assert z.comment.decode()==meta['revision']
            for fn in sorted(z.namelist()):
                if not fn.endswith('.notes.tsv'):
                    continue
                work = Path(fn).name.removesuffix('.notes.tsv')
                group, arm = ('HWV430d','test') if name=='handel_keyboard' else dcml_split(name,work)
                if arm!=split:
                    continue
                count['movements']+=1
                for x,y,sig,endpoint,distance in build(z,work,count):
                    rows.append((x,y,sig,endpoint,distance,name,name+'/'+group,name+'/'+work))
                    groups_seen.add(name+'/'+group)
                    count['observations']+=1
        if count:
            ledger[name]={'source':meta,'counts':dict(count)}
    x,y,sig,endpoint,distance,source,group,work=zip(*rows)
    OUT.mkdir(parents=True,exist_ok=True)
    path = OUT/(split+'.npz')
    np.savez_compressed(path,x=np.asarray(x,dtype=float),y=np.asarray(y,dtype=float),
                        sig=sig,endpoint=endpoint,distance=distance,source=source,group=group,work=work)
    audit=dict(archives=ledger,groups=sorted(groups_seen),split=split,movements=len(set(work)),
               observations=len(y),upper_motion=sum(y),meters=Counter(sig),distance=Counter(distance),
               endpoints=Counter(endpoint),features=FEATURES,sha256=digest(path),
               code={str(p.relative_to(ROOT)):digest(p) for p in (HERE/'extract_meter.py', HERE/'meter22.py',
               ROOT/'pretrain/specials/left/extract.py',ROOT/'pretrain/specials/divisions/keyboard.py')})
    save(OUT/(split+'.json'),audit)
    print(split,len(y),len(groups_seen),len(set(work)),Counter(sig),Counter(endpoint))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('split',nargs='+',choices=('train','dev','test'))
    args=parser.parse_args()
    for name in args.split:
        extract(name)
