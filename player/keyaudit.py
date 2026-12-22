"""Check physical key reuse on disk, independently of the renderer.

    python3 keyaudit.py --test
    python3 keyaudit.py ../v6 > results/baseline-keys.json
    python3 keyaudit.py . > results/keys.json

The reader only needs Python's standard library. It accepts this engine's
four-track, explicit-status format-1 MIDI. All threshold comparisons use
integer microseconds times PPQ integrated from the file's tempo events.
Audio positions in examples add the engine's lead-in (normally 130 ms).
The limits are engineering targets, not measurements of a specific action.
"""
from bisect import bisect_right
from collections import Counter, defaultdict
import json
from pathlib import Path
import struct
import sys

MIN_ATTACK_MS = 145
MIN_RELEASE_MS = 48
GROUP_MS = 60
CHORD_MS = 500
LONG_MS = 1000
TRACKS = ('written_bass', 'left_addition', 'right')


def require(condition, msg):
    if not condition:
        raise ValueError(msg)


def decode(raw):
    """Return tick tuples (start, stop, pitch, track), tempo map and PPQ."""
    length, fmt, tracks, ppq = struct.unpack_from('>IHHH',raw,4)
    require(raw[:4]==b'MThd' and (length,fmt,tracks)==(6,1,4)
            and 0<ppq<32768, 'Expected 4-track format-1 PPQ MIDI')
    pos = 14
    tempos = []
    notes = []
    def vlq():
        nonlocal pos
        value = 0
        for _ in range(4):
            b = raw[pos]
            pos += 1
            value = 128*value + (b & 127)
            if b < 128:
                return value
        raise ValueError('Invalid MIDI VLQ')
    for tr in range(-1,3):
        require(raw[pos:pos+4]==b'MTrk', 'Missing track')
        end = pos + 8 + struct.unpack_from('>I',raw,pos+4)[0]
        pos += 8
        tick = 0
        live = defaultdict(list)
        closed = False
        while pos < end:
            tick += vlq()
            status = raw[pos]
            pos += 1
            if status == 255:
                meta = raw[pos]
                pos += 1
                n = vlq()
                if meta == 81:
                    period = int.from_bytes(raw[pos:pos+n],'big')
                    require(tr==-1 and n==3 and period>0, 'Bad tempo event')
                    tempos.append((tick,period))
                elif meta == 47:
                    require(n==0 and pos==end,'Bad end of track')
                    closed = True
                pos += n
                continue
            require(tr>=0 and status&15==tr, 'Wrong MIDI channel')
            kind = status>>4
            if kind==12:
                pos += 1
                continue
            require(kind in (8,9), 'Unsupported status')
            m,v = raw[pos:pos+2]
            pos += 2
            require(m<128 and v<128, 'Bad note event')
            if kind==9 and v:
                live[m].append(tick)
            else:
                require(live[m], 'Note off without note on')
                start = live[m].pop(0)
                require(start<tick, 'Nonpositive key duration')
                notes.append((start,tick,m,tr))
        require(pos==end and closed and not any(live.values()), 'Unfinished track')
    require(pos==len(raw) and notes, 'No notes or trailing data')
    return sorted(notes),tempos,ppq


def clock(tempos):
    """Exact time numerator at a tick, with denominator PPQ*1e6 for seconds."""
    require(tempos and tempos[0][0]==0, 'Missing initial tempo')
    ticks,periods = zip(*tempos)
    accum = [0]
    for i,t in enumerate(ticks[1:]):
        require(t>ticks[i], 'Nonincreasing tempo events')
        accum.append(accum[-1] + (t-ticks[i])*periods[i])
    def time(t):
        i = bisect_right(ticks,t)-1
        return accum[i] + (t-ticks[i])*periods[i]
    return time


FIELDS = ('notes','written_bass','left_addition','right','same_key_pairs',
          'under_145ms','reset_under_48ms','negative_reset','affected_strikes',
          'affected_written_bass','affected_left_addition','affected_right','affected_changed_track',
          'same_key_145_to_500ms','same_key_500_to_1000ms','alternating_neighbour_returns',
          'direct_single_repeats_500ms','direct_single_repeats_500_to_1000ms',
          'rh_groups','rh_chords','hammer_pairs','hammer_exact','hammer_partial',
          'long_chord_pairs','long_chord_exact','busiest_chain_extra_groups')


def scan(notes,tempos,ppq,lead=.13):
    time = clock(tempos)
    unit = 1000*ppq
    def ms(diff):
        return round(diff/unit,4)
    def location(x):
        return round(x/(1000*unit)+lead,5)
    rows = [(time(a),time(b),m,tr) for a,b,m,tr in sorted(notes)]
    c = Counter(dict.fromkeys(FIELDS,0))
    worst = {}
    failures = []
    long_examples = []
    prev = {}
    groups = []
    def update(name,metric,row):
        if name not in worst or row[metric]<worst[name][metric]:
            worst[name] = row
    for a,b,m,tr in rows:
        c['notes'] += 1
        c[TRACKS[tr]] += 1
        if m in prev:
            t,u,old = prev[m]
            c['same_key_pairs'] += 1
            attack = a-t
            reset = a-u
            fast = attack < MIN_ATTACK_MS*unit
            tight = reset < MIN_RELEASE_MS*unit
            c['under_145ms'] += fast
            c['reset_under_48ms'] += tight
            c['negative_reset'] += reset<0
            c['same_key_145_to_500ms'] += MIN_ATTACK_MS*unit<=attack<=CHORD_MS*unit
            c['same_key_500_to_1000ms'] += CHORD_MS*unit<attack<=LONG_MS*unit
            row = dict(midi=m,from_s=location(t),to_s=location(a),
                       from_track=TRACKS[old],to_track=TRACKS[tr],
                       attack_ms=ms(attack),reset_ms=ms(reset))
            update('shortest_attack','attack_ms',row)
            update('shortest_reset','reset_ms',row)
            if fast or tight:
                c['affected_strikes'] += 1
                c['affected_'+TRACKS[tr]] += 1
                c['affected_changed_track'] += old!=tr
                failures.append(row)
        prev[m] = a,b,tr
        if tr==2:
            if not groups or a-groups[-1][0]>GROUP_MS*unit:
                groups.append((a,set()))
            groups[-1][1].add(m)
    c['rh_groups'] = len(groups)
    c['rh_chords'] = sum(len(p)>=2 for t,p in groups)
    chain = max_chain = 0
    for i in range(1,len(groups)):
        a,left = groups[i-1]
        b,right = groups[i]
        common = left & right
        dt = b-a
        if i>=2:
            t,prior = groups[i-2]
            if len(prior)==len(left)==len(right)==1 and prior==right and b-t<=CHORD_MS*unit:
                # A shape only. There are no ornament labels in this MIDI.
                c['alternating_neighbour_returns'] += 1<=abs(next(iter(prior))-next(iter(left)))<=2
        if len(left)==1 and left==right:
            c['direct_single_repeats_500ms'] += dt<=CHORD_MS*unit
            c['direct_single_repeats_500_to_1000ms'] += CHORD_MS*unit<dt<=LONG_MS*unit
        if len(common)<2 or dt>LONG_MS*unit:
            chain = 0
            continue
        row = dict(from_s=location(a),to_s=location(b),attack_ms=ms(dt),
                   from_keys=sorted(left),to_keys=sorted(right),shared=sorted(common))
        if dt<=CHORD_MS*unit:
            chain += 1
            max_chain = max(max_chain,chain)
            c['hammer_pairs'] += 1
            c['hammer_exact' if left==right else 'hammer_partial'] += 1
            update('shortest_hammer','attack_ms',row)
            failures.append(row)
        else:
            chain = 0
            c['long_chord_pairs'] += 1
            c['long_chord_exact'] += left==right
            long_examples.append(row)
    c['busiest_chain_extra_groups'] = max_chain
    return dict(counts=dict(c),worst=worst,
                passed=not failures,violations=failures,long_chords=long_examples)


def audit(folder):
    folder = Path(folder)
    report = {}
    errors = {}
    worst = {}
    totals = Counter()
    chain = 0
    paths = sorted((folder/'listening').glob('*.mid'))
    for f in paths:
        try:
            meta=folder/'results'/f.with_suffix('.json').name
            lead=.13
            if meta.exists():
                lead=json.loads(meta.read_text()).get('gain_info',{}).get('offset',lead)
            info = scan(*decode(f.read_bytes()),lead=lead)
            report[f.stem] = info
            totals.update(info['counts'])
            chain=max(chain,info['counts']['busiest_chain_extra_groups'])
            for name,row in info['worst'].items():
                field = 'reset_ms' if name=='shortest_reset' else 'attack_ms'
                if name not in worst or row[field]<worst[name][field]:
                    worst[name] = dict(file=f.stem,**row)
        except Exception as e:
            errors[f.stem] = f'{type(e).__name__} {e}'
    totals['busiest_chain_extra_groups'] = chain
    passed = sum(r['passed'] for r in report.values())
    totals.update(files=len(paths),passed_files=passed,
                  failed_files=len(paths)-passed,errors=len(errors))
    if not paths:
        errors['listening']='No MIDI files'
        totals['errors']=1
    return dict(passed=bool(paths) and passed==len(paths),summary=dict(totals),worst=worst,
                thresholds_ms=dict(minimum_same_pitch_attack=MIN_ATTACK_MS,
                    minimum_key_release=MIN_RELEASE_MS,group_window=GROUP_MS,
                    adjacent_chords=CHORD_MS,diagnostic_limit=LONG_MS),
                definitions=[
                    'Times in seconds include each recording lead-in. MIDI alone supplies all key timing and track data.',
                    'Same-key checks span tracks. Affected strike counts the later attack once if either limit fails. Track counts classify the later attack.',
                    'A right-hand group includes attacks up to 60 ms after its first attack. A hammer pair shares at least two exact pitches with the previous right-hand group at most 500 ms earlier. Exact means both entire pitch sets agree.',
                    'The longest hammer chain has busiest_chain_extra_groups plus one groups when hammer_pairs is positive. A single repeat is two adjacent singleton groups. A neighbour return is three singleton groups A B A with a one- or two-semitone step inside 500 ms.',
                    'Longer overlaps of group pitch sets, single repeats and neighbour returns are descriptive. They neither trigger failures nor waive key recovery checks.',
                    'These are model targets, not a measured minimum for every instrument. This screen does not certify physical playability.'
                ],files=report,errors=errors)


def selftest():
    # One tick per ms for the fixed-clock synthetic cases.
    def test(notes):
        return scan(notes,[(0,1000000)],1000,0)
    assert test([(0,97,64,2),(145,260,64,2)])['passed']
    assert test([(0,98,64,2),(145,260,64,2)])['counts']['reset_under_48ms']==1
    assert test([(0,10,64,2),(144,260,64,2)])['counts']['under_145ms']==1
    h=test([(0,200,64,2),(90,160,64,0)])['counts']
    assert h['negative_reset']==h['affected_changed_track']==h['affected_written_bass']==h['affected_strikes']==1
    assert test([(0,45,64,2),(70,119,66,2),(150,260,64,2)])['counts']['alternating_neighbour_returns']==1
    q=[(0,80,60,2),(60,260,65,2),(500,800,60,2),(530,800,65,2)]
    assert test(q)['counts']['hammer_exact']==1
    assert test(q+[(531,800,70,2)])['counts']['hammer_partial']==1
    assert test(q+[(250,330,72,2)])['passed']
    assert test(q+[(250,330,40,0)])['counts']['hammer_pairs']==1
    assert test(q[:2]+[(501,800,60,2),q[-1]])['counts']['long_chord_exact']==1
    assert test([(0,120,60,2),(60,120,62,2),(119,170,64,2)])['counts']['rh_groups']==2
    # Tempo change in a key gap. 100 ticks at 1 ms, 90 ticks at 0.5 ms.
    changemap=[(0,1000000),(100,500000)]
    assert scan([(0,97,64,2),(190,300,64,2)],changemap,1000)['passed']
    assert not scan([(0,97,64,2),(189,300,64,2)],changemap,1000)['passed']
    # Manually encoded standard file, independent of the project writer.
    def track(data):
        data+=bytes.fromhex('00 ff 2f 00')
        return b'MTrk'+struct.pack('>I',len(data))+data
    raw=(b'MThd'+struct.pack('>IHHH',6,1,4,1000)+
         track(bytes.fromhex('00 ff 51 03 0f4240 64 ff 51 03 07a120'))+
         track(b'')+track(b'')+track(bytes.fromhex('00 92 40 40 61 82 40 00 5d 92 40 40 6e 82 40 00')))
    assert scan(*decode(raw))['passed']
    print('Synthetic tempo, reset, retrigger, track, alternation and chord checks passed.')


if __name__=='__main__':
    if sys.argv[1:]==['--test']:
        selftest()
    else:
        print(json.dumps(audit(sys.argv[1] if len(sys.argv)>1 else Path(__file__).parent),
                         indent=1,allow_nan=False))
