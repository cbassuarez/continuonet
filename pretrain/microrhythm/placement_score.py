"""Join the Couperin attack corpus to the written score, using rational quarter times."""
import csv
import hashlib
import io
import json
import zipfile
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from fractions import Fraction as F
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / 'local/work'
OUT = ROOT / 'local/rhythm/micro-05/score'
EXCLUDE = '08_huitieme_prelude'
CONSONANT = {0, 3, 4, 7, 8, 9}


def time(r):
    return F(r['quarterbeats_all_endings'])


def read(z, name, kind):
    path = f"{z.namelist()[0].split('/')[0]}/{kind}/{name}.{kind}.tsv"
    return list(csv.DictReader(io.StringIO(z.read(path).decode('utf-8-sig')), delimiter='\t'))


def measures(table):
    """Written order. Break contexts at forks, returns, repeat signs and ending changes."""
    incoming = Counter()
    for m in table:
        m['next_mc'] = list(map(int, m['next'].split(',')))
        incoming.update(m['next_mc'])
    bars, t, prev, seg = {}, F(0), None, 0
    for m in table:
        mc = int(m['mc'])
        if (not prev or 'start' in m['repeats'] or 'end' in prev['repeats']
                or prev['next_mc'] != [mc] or incoming[mc] != 1
                or prev.get('volta') != m.get('volta')):
            seg += 1
        end = t + 4*F(m['act_dur'])
        bars[mc] = dict(m, start=t, end=end, seg=seg)
        prev, t = m, end
    return bars


def upper(notes, bars, stats):
    fresh, carry, ties = defaultdict(list), defaultdict(list), defaultdict(list)
    for r in sorted((n for n in notes if n['staff']=='1'),
                    key=lambda n: (time(n), int(n['voice']), int(n['chord_id']), int(n['midi']))):
        t, k, v = time(r), int(r['midi']), int(r['voice'])
        idx, tie = int(r['chord_id']), r['tied']
        end = t + 4*F(r['duration'])
        seg = bars[int(r['mc'])]['seg']
        item = dict(key=k, end=end, times=[], seg=seg, uncertain=False, last_voice=v)
        if tie in ('0', '-1'):
            carry[idx].append(k)
            choices = [x for x in ties[k] if x['end']==t]
            if choices:
                item = min(choices, key=lambda x: x['last_voice']!=v)
                ties[k].remove(item)
                item['times'].append(t)
                item['end'] = end
                item['uncertain'] |= len(choices)>1 or item['seg']!=seg or item['last_voice']!=v
                item['last_voice'] = v
                stats['matched_upper_links'] += 1
            else:
                stats['unmatched_upper_ends'] += 1
        else:
            fresh[idx].append(item)
        if tie in ('0', '1'):
            ties[k].append(item)
    for items in ties.values():
        for item in items:
            item['uncertain'] = True
            stats['unmatched_upper_starts'] += 1
    return fresh, carry


def bass_line(notes, bottom):
    starts, edges = defaultdict(list), set()
    for n in notes:
        if int(n['staff']) != bottom:
            continue
        t = time(n)
        end = t + 4*F(n['duration'])
        starts[t].append((int(n['midi']), end, n['tied'] in ('0', '-1')))
        edges.update([t, end])
    ticks = sorted(edges)
    line, active = {}, []
    for t in ticks:
        active = [x for x in active if x[1] > t] + starts[t]
        bass = min((k for k, _, _ in active), default=None)
        line[t] = (bass, any(k==bass and not tied for k, _, tied in starts[t]),
                   len(set(k for k, _, _ in active)))
    def at(t, before=False):
        i = (bisect_left if before else bisect_right)(ticks, t)-1
        if i < 0:
            return None, False, 0
        b, attack, n = line[ticks[i]]
        return b, attack and ticks[i]==t, n
    return ticks, at


def annotations(chords, harmony, bars, bottom):
    # A new entry always supersedes its predecessor. Never extend past a segment.
    def index(table, figure):
        entries = {}
        for r in table:
            t, seg = time(r), bars[int(r['mc'])]['seg']
            if figure:
                data = [r[f'thoroughbass_level_{i}'] for i in range(1, 5)
                        if r.get(f'thoroughbass_level_{i}')]
                end = t + 4*F(r.get('thoroughbass_duration') or '0')
            else:
                data = {k:r.get(k, '') for k in ('globalkey','localkey','numeral','figbass','chord_type')}
                if not data['numeral']:
                    data = None
                end = t + F(r.get('duration_qb') or '0')
            entries[t] = seg, end, data
        ticks = sorted(entries)
        def at(t, seg):
            j = bisect_right(ticks,t)-1
            if j>=0:
                s, end, data = entries[ticks[j]]
                if s==seg and (t==ticks[j] or t<end):
                    return data
            return [] if figure else None
        return entries, at
    figs = [r for r in chords if r['event']=='FiguredBass' and int(r['staff'])==bottom]
    figures, fig_at = index(figs, True)
    return figures, fig_at, index(harmony, False)[1]


def movement(z, part, stats):
    name = part['name']
    bars = measures(read(z,name,'measures'))
    end_seg = {m['seg']:m['end'] for m in bars.values()}
    chords = read(z,name,'chords')
    notes = [n for n in read(z,name,'notes') if not n.get('gracenote')]
    bottom = max(int(n['staff']) for n in notes)
    try:
        harmony = read(z,name,'harmonies')
    except KeyError:
        stats['tracks_without_harmony_table'] += 1
        harmony = []
    figures, fig_at, harmony_at = annotations(chords,harmony,bars,bottom)
    upper_chords = {int(r['chord_id']):r for r in chords if r['event']=='Chord'
                    and r['staff']=='1' and not r.get('gracenote')}
    fresh, carry = upper(notes,bars,stats)
    ticks, at = bass_line(notes,bottom)
    voices, rows = defaultdict(list), []
    assert len(fresh)==len(part['rows'])
    for orig in part['rows']:
        idx = orig['chord_id']
        chord, items, bar = upper_chords[idx], fresh[idx], bars[orig['mc']]
        t, seg = time(chord), bar['seg']
        beat = 4*F(chord['mn_onset'])
        assert t==bar['start']+4*F(chord['mc_onset']) and float(t)==orig['t']
        assert beat==4*(F(bar['mc_offset'])+F(chord['mc_onset'])) and float(beat)==orig['beat']
        assert int(chord['mc'])==orig['mc'] and int(chord['voice'])==orig['voice']
        assert orig['timesig']==bar['timesig'] and orig['volta']==bar.get('volta','')
        assert orig['keys']==[i['key'] for i in items]
        assert orig['holds']==[float(i['end']-t) for i in items]
        assert orig['d']==float(4*F(chord['duration']))
        num, den = map(int,orig['timesig'].split('/'))
        compound = num>=6 and num%3==0
        unit = F(12 if compound else 4,den)
        before = at(t,True)[0] if t!=bar['start'] or bar['start']==0 or bars[orig['mc']-1]['seg']==seg else None
        b, attack, npitches = at(t)
        assert orig['bass']==b and orig['fig']==(figures[t][2] if t in figures else [])
        crossings = []
        for item in items:
            key = item['key']
            end = min(item['end'],end_seg[seg])
            for tick in ticks[bisect_right(ticks,t):bisect_left(ticks,end)]:
                old, new = at(tick,True)[0], at(tick)[0]
                if new is None or new==old:
                    continue
                prior = None if old is None else (key-old)%12
                iv = (key-new)%12
                prep = prior in CONSONANT and iv not in CONSONANT and key>max(old,new)
                crossings.append(dict(t=float(tick),t_q=str(tick),key=key,from_bass=old,bass=new,
                                      interval=iv,from_interval=prior,prepared=prep,
                                      at_tie=tick in item['times'],bass_attack=at(tick)[1]))
        crossings.sort(key=lambda x:(x['t'],x['key']))
        row = dict(orig, name=name,track=name,group=part['group'],segment=seg,mn=int(bar['mn']),
                   t_q=str(t),pickup=bool(F(bar['mc_offset'])),meter_q=4*num/den,beat_unit=float(unit),
                   beat_index=beat//unit,beat_phase=float(beat/unit%1),on_beat=beat%unit==0,
                   compound=compound,keysig=int(bar['keysig']),bass_before=before,bass_attack=attack,
                   bass_change=before is not None and b is not None and before!=b,
                   bass_held=b is not None and before==b and not attack,bass_pitch_count=npitches,
                   fig_active=fig_at(t,seg),interval=None if b is None else (orig['keys'][-1]-b)%12,
                   tied_in=carry[idx],tie_times=[[float(x) for x in i['times']] for i in items],
                   tie_times_q=[[str(x) for x in i['times']] for i in items],
                   tie_uncertain=any(i['uncertain'] for i in items),crossings=crossings,
                   suspension=any(c['prepared'] for c in crossings),harmonic=harmony_at(t,seg))
        assert all(row[k]==v for k,v in orig.items())
        voices[seg,orig['voice']].append(row)
        rows.append(row)
    for seq in voices.values():
        for j, row in enumerate(seq):
            row['prev_bass'] = seq[j-1]['bass'] if j else None
            nxt = seq[j+1] if j+1<len(seq) else None
            row['next_bass'] = nxt['bass'] if nxt else None
            row['suspension_step'] = False
            if nxt and nxt['bass'] is not None and not row['tie_uncertain']:
                for c in row['crossings']:
                    if c['prepared'] and c['bass']==nxt['bass'] and any(
                        i['key']==c['key'] and i['end']==F(nxt['t_q']) and
                        any(i['key']-k in (1,2) and (k-nxt['bass'])%12 in CONSONANT for k in nxt['keys'])
                        for i in fresh[row['chord_id']]):
                        row['suspension_step'] = True
    stats['segments'] += len(end_seg)
    return rows


def main():
    OUT.mkdir(exist_ok=True,parents=True)
    raw = (WORK/'signs20/signs.json').read_bytes()
    summary = json.loads((WORK/'signs20/summary.json').read_text())
    sha = hashlib.sha256(raw).hexdigest()
    assert sha==summary['sha256']
    parts = json.loads(raw)
    assert len(parts)==100 and sum(p['name']==EXCLUDE for p in parts)==1
    rows, stats = [], Counter()
    for coll in ('clavecin','concerts'):
        path = WORK/'v20/corpus20'/(coll+'.zip')
        assert hashlib.sha256(path.read_bytes()).hexdigest()==summary['files'][coll]['sha256']
        with zipfile.ZipFile(path) as z:
            for p in parts:
                if p['name']!=EXCLUDE and (p['group']=='clavecin')==(coll=='clavecin'):
                    rows.extend(movement(z,p,stats))
    assert len(rows)==len(set((r['track'],r['chord_id']) for r in rows))
    assert [r['track'] for r in rows]==[p['name'] for p in parts if p['name']!=EXCLUDE for _ in p['rows']]
    output = ''.join(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n' for r in rows).encode()
    (OUT/'rows.jsonl').write_bytes(output)
    stats.update(rows=len(rows), tracks=len(set(r['name'] for r in rows)),
                 bass_missing=sum(r['bass'] is None for r in rows),
                 crossings=sum(len(r['crossings']) for r in rows),
                 at_tie=sum(x['at_tie'] for r in rows for x in r['crossings']))
    stats.update({k:sum(bool(r[k]) for r in rows) for k in ('pickup','on_beat','fig','fig_active',
                  'harmonic','tied_in','tie_uncertain','suspension','suspension_step')})
    audit = dict(counts=stats,excluded=EXCLUDE,signs_sha256=sha,archives=summary['files'],
                 rows_sha256=hashlib.sha256(output).hexdigest(),
                 by_track=Counter(r['name'] for r in rows))
    (OUT/'audit.json').write_text(json.dumps(audit,indent=2)+'\n')
    print(stats)


if __name__=='__main__':
    main()
