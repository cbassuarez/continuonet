"""Read-only Couperin pedal episodes in exact quarter units, no score export.

Sources: J. Hentschel, Y. Rammos, M. Neuwirth and M. Rohrmeier, DCMLab
couperin_clavecin (doi:10.5281/zenodo.14984598) and couperin_concerts
(doi:10.5281/zenodo.15027239). Retain the source READMEs' CC BY-NC-SA 4.0
and the CC BY-NC 4.0 citation notices. See local/work/signs20/README.md.
The extraction derives contiguous bass stretches, all sounding notes and
intersection with analytical annotations. The latter are not source figures.
"""
from collections import Counter, defaultdict
import csv
from fractions import Fraction as F
from functools import lru_cache
from hashlib import sha256
from io import StringIO
from pathlib import Path
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[2]
ARCHIVES={
    'concerts':'569dc86af28fa08b87fc4b9a8d6fb110b29f22420d565a75b4dde04332ca60b1',
    'clavecin':'d5a3ca1ca62b26f2f4f502908c3b2df0954715b32071d24a822b0debaa8c7806',
}
TRAIN_PREFIX=tuple(f'c{i:02}n' for i in range(5,11))+tuple(f'{i:02}_' for i in range(8))
HELD_PREFIX=tuple(f'c{i:02}n' for i in range(11,15))+('parnasse_',)


def _read(z, name, kind):
    path=f"{z.namelist()[0].split('/')[0]}/{kind}/{name}.{kind}.tsv"
    return list(csv.DictReader(StringIO(z.read(path).decode('utf-8-sig')),delimiter='\t'))


def _clock(measures):
    """Break at repeat signs, forks, joins, voltas and changes of meter."""
    for row in measures:
        row['links']=[int(x) for x in row['next'].split(',')]
    incoming=Counter(j for row in measures for j in row['links'])
    bars={}
    t,segment,prev=F(0),0,None
    for row in measures:
        i=int(row['mc'])
        if (prev is None or 'start' in row['repeats'] or 'end' in prev['repeats']
                or prev['links']!=[i] or incoming[i]!=1 or prev.get('volta')!=row.get('volta')
                or prev['timesig']!=row['timesig']):
            segment+=1
        end=t+4*F(row['act_dur'])
        bars[i]=(segment,t,end,row['timesig'])
        t,prev=end,row
    return bars


def _streaks(lower, higher):
    """The bottom staff must sound continuously and never be undercut.

    Start with a genuine attack. If another part briefly dips below the
    pedal, its disappearance cannot create a new bass attack.
    """
    by=defaultdict(list)
    for is_low,events in ((True,lower),(False,higher)):
        for m,t,u,new in events:
            by[t].append((m,u,new,is_low))
            by[u]
    old,start,attacks,active=None,None,[],[]
    for t,extra in sorted(by.items()):
        active=[r for r in active if r[1]>t]+extra
        floor=min((r[0] for r in active),default=None)
        low=min((r[0] for r in active if r[3]),default=None)
        now=low if low==floor else None
        if old!=now:
            if old is not None and attacks and t-start>=4:
                yield old,start,t,attacks
            start,attacks=t,[]
        if any(m==now and new and is_low for m,u,new,is_low in extra):
            if not attacks:
                start=t
            attacks.append(t)
        old=now


def sounding(events,t):
    """Distinct pitches including the bass. Note-off is exclusive."""
    return tuple(sorted({m for m,a,b,_ in events if a<=t<b}))


@lru_cache(maxsize=2)
def _library(held):
    result=[]
    meters={}
    for kind,digest in ARCHIVES.items():
        if held and kind=='clavecin':
            continue
        path=ROOT/f'local/work/v20/corpus20/{kind}.zip'
        if sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError(f'Different DCMLab archive {kind}')
        with ZipFile(path) as z:
            for member in sorted(z.namelist()):
                if not member.endswith('.notes.tsv'):
                    continue
                name=member.split('/')[-1].split('.')[0]
                if not name.startswith(HELD_PREFIX if held else TRAIN_PREFIX):
                    continue
                bars=_clock(_read(z,name,'measures'))
                meters[name]=tuple((t,u,meter) for _,t,u,meter in bars.values())
                notes=[n for n in _read(z,name,'notes') if not n.get('gracenote')]
                bottom=max(int(r['staff']) for r in notes)
                lower,higher=defaultdict(list),defaultdict(list)
                for n in notes:
                    seg,bar,stop,signature=bars[int(n['mc'])]
                    t=F(n['quarterbeats_all_endings'])
                    u=t+4*F(n['duration'])
                    assert t==bar+4*F(n['mc_onset']) and bar<=t<u<=stop
                    assert n['timesig']==signature
                    target=lower if int(n['staff'])==bottom else higher
                    target[seg].append((int(n['midi']),t,u,n['tied'] not in ('0','-1')))
                try:
                    annotations=_read(z,name,'harmonies')
                except KeyError:
                    annotations=[]
                harmonies=defaultdict(list)
                for r in annotations:
                    if not r['numeral'] or not r.get('duration_qb'):
                        continue
                    seg=bars[int(r['mc'])][0]
                    t=F(r['quarterbeats_all_endings'])
                    u=t+F(r['duration_qb'])
                    if t<u:
                        harmonies[seg].append((t,u,r['localkey'],r['chord'],r.get('pedal',''),
                            r['timesig'],r['chord_tones'],r['globalkey'],r['root'],r['bass_note']))
                for seg,low in sorted(lower.items()):
                    events=tuple(sorted(low+higher[seg],key=lambda r:(r[1],r[0],r[2])))
                    marks=sorted(harmonies[seg],key=lambda r:r[0])
                    for m,t,u,attacks in _streaks(low,higher[seg]):
                        h=[]
                        for i,(a,b,*rest) in enumerate(marks):
                            if i+1<len(marks):
                                b=min(b,marks[i+1][0])
                            if max(t,a)<min(u,b):
                                h.append((max(t,a),min(u,b),*rest))
                        result.append((name,m,t,u,tuple(attacks),tuple(h),events))
    assert len(meters)==(26 if held else 47),len(meters)
    return tuple(result),meters


def meter(name,t):
    """Written time signature at the given absolute quarter position."""
    if not name.startswith(TRAIN_PREFIX+HELD_PREFIX):
        raise ValueError('Unselected movement')
    bars=_library(name.startswith(HELD_PREFIX))[1][name]
    return next(sig for a,b,sig in bars if a<=t<b)


def couperin(held=False):
    """Yield title, MIDI bass, start, stop, attack times, harmonies, events.

    All positions are absolute Fractions on the written all-endings axis.
    Events cover the entire continuous segment and include the bass, as
    (MIDI, onset, stop, fresh). Tied portions are marked fresh=False.
    Harmony rows are (onset, stop, localkey, chord, pedal, timesig,
    chord_tones, globalkey, root, bass_note) clipped to the pedal.
    Root, chord tones and bass_note are DCML fifth coordinates.
    held=True returns only diagnostic Concerts 11–14 and Parnasse.
    Concerts 1–4 and the eighth prelude are unconditionally excluded.
    """
    if type(held) is not bool:
        raise ValueError('Use an explicit Boolean split')
    yield from _library(held)[0]


def check():
    def bouts(low,high=()):
        return [(m,t,u,len(a)) for m,t,u,a in _streaks(low,high)]
    attack=(50,0,4,True)
    low=[attack,(50,4,8,False),(50,8,12,True)]
    assert bouts(low)==[(50,0,12,2)]
    assert bouts(low,[(49,3,5,True)])==[(50,8,12,1)]
    assert bouts(low,[(58,1,9,True)])==[(50,0,12,2)]
    assert bouts([attack,(50,5,9,True)])==[(50,0,4,1),(50,5,9,1)]
    assert bouts([attack,(48,2,3,True)])==[]
    for held in (False,True):
        counts=Counter()
        names=set()
        for name,m,t,u,attacks,h,events in couperin(held):
            assert name.startswith(HELD_PREFIX if held else TRAIN_PREFIX)
            assert u-t>=4 and t==attacks[0]
            names.add(name)
            edges={x for _,a,b,_ in events for x in (a,b) if t<=x<u}
            assert t in edges and all(sounding(events,x)[0]==m for x in edges)
            assert all(a<b and t<=a and b<=u and rest[3]==meter(name,a) for a,b,*rest in h)
            assert all(a[1]<=b[0] for a,b in zip(h,h[1:]))
            counts[len(attacks)>1,len({v[2:4] for v in h})>1]+=1
        print('held' if held else 'train',len(names),'movements',sum(counts.values()),'runs',counts)


if __name__=='__main__':
    check()
