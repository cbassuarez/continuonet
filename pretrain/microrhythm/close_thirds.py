"""Audit thirds at Couperin's annotated local-minor authentic cadences, without fitting."""
import csv
import hashlib
import io
import json
import re
import zipfile
from collections import Counter
from fractions import Fraction as F
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BANK = ROOT/'local/work/v20/corpus20'
OUT = ROOT/'local/rhythm/micro-07/thirds'
EXCLUDE = '08_huitieme_prelude'


def time(r):
    return F(r['quarterbeats_all_endings'])


def tonic(h):
    # DCML pitch spelling counts fifths up from C. Roman degrees follow the global mode.
    g, loc = h['globalkey'], h['localkey']
    home = 'FCGDAEB'.index(g[0].upper())-1+7*(g.count('#')-g.count('b',1))
    steps = [0,2,-3,-1,1,-4,-2] if g[0].islower() else [0,2,4,-1,1,3,5]
    degree = ['I','II','III','IV','V','VI','VII'].index(loc.lstrip('b').upper())
    return home + steps[degree] - 7*loc.count('b')


def pitch(tpc):
    return 'FCGDAEB'[(tpc+1)%7] + ('#' if tpc>=0 else 'b')*abs((tpc+1)//7)


def quality(values):
    return {frozenset():'absent',frozenset({-3}):'minor',frozenset({4}):'major'}.get(frozenset(values),'mixed')


def figures(values, key):
    # Resolve an explicitly notated third by letter and accidental. Leave plain 3 unresolved.
    thirds = []
    for fig in values:
        match = re.fullmatch('([#hb])3_*',fig)
        if match:
            tpc = (key+4+1)%7-1+7*{'#':1,'b':-1,'h':0}[match[1]]
            thirds.append(tpc-key)
    return quality(thirds)


def audit(z, path):
    def read(kind):
        source = path.replace('harmonies',kind)
        return list(csv.DictReader(io.StringIO(z.read(source).decode('utf-8-sig')),delimiter='\t'))
    name = Path(path).name.split('.')[0]
    hs = [x for x in read('harmonies') if x['numeral']]
    ns = [x for x in read('notes') if not x.get('gracenote')]
    notes = [(time(n),time(n)+4*F(n['duration']),int(n['staff']),int(n['midi']),int(n['tpc']),n['name']) for n in ns]
    bottom = max(n[2] for n in notes)
    fig = {time(r):[v for k,v in r.items() if k.startswith('thoroughbass_level_') and v]
           for r in read('chords') if r['event']=='FiguredBass' and int(r['staff'])==bottom}
    ms = {r['mc']:r for r in read('measures')}
    for i,h in enumerate(hs):
        if (h['cadence'] not in ('PAC','IAC') or h['localkey_is_minor']!='1'
                or h['numeral'] not in ('I','i') or h['root']!='0' or h['relativeroot']):
            continue
        t = time(h)
        prev = hs[i-1] if i else None
        nxt = hs[i+1] if i+1<len(hs) else None
        key = tonic(h)
        current = [n for n in notes if n[0]<=t<n[1]]
        bass = min((n for n in current if n[2]==bottom),key=lambda n:n[3],default=None)
        written = quality(n[4]-key for n in current if n[4]-key in (-3,4))
        fs = fig.get(t,[])
        explicit = figures(fs,key)
        label = 'major' if h['numeral']=='I' else 'minor'
        direct = {written,explicit}-{'absent'}
        evidence = 'unknown' if not direct else next(iter(direct)) if len(direct)==1 else 'conflict'
        def context(x):
            return f"{pitch(tonic(x))}{'m' if x['localkey_is_minor']=='1' else ''} {x['chord']}" if x else None
        later = next((q for q in hs[i+1:] if q['cadence'] in ('PAC','IAC')),None)
        via_v = bool(prev and prev['numeral']=='V' and not prev['relativeroot']
                     and prev['localkey']==h['localkey'] and prev['globalkey']==h['globalkey'])
        bar = ms[h['mc']]
        clear = bool(nxt and not h.get('volta') and not nxt.get('volta') and
                     (nxt['mc']==h['mc'] or bar['next']==nxt['mc']))
        future = hs[i+1:i+4]
        # Is the tonic also one perfect fifth above a nearby key or chord root?
        pivot = any(key-tonic(q)==1 or (q['root'] and key-tonic(q)-int(q['root'])==1) for q in future)
        series = bool(later and clear and via_v and bass and bass[4]==key and h['bass_note']=='0')
        yield dict(piece=name,mn=int(h['mn']),mc=int(h['mc']),quarter=str(t),global_key=h['globalkey'],
                   local=h['localkey'],tonic=pitch(key),cadence=h['cadence'],analysis=label,
                   previous=context(prev),next=[context(q) for q in future],
                   next_cadence_mn=int(later['mn']) if later else None,volta=h.get('volta',''),
                   notes=[n[-1] for n in sorted(current,key=lambda n:n[3])],
                   bass_tonic=bool(bass and bass[4]==key),fig=fs,figure_third=explicit,
                   written_third=written,evidence=evidence,internal=bool(nxt),
                   continuing_series=series,possible_dominant=h['localkey']=='v' or pivot)


def counts(rows):
    return dict(n=len(rows),analysis=dict(Counter(x['analysis'] for x in rows)),
                notes=dict(Counter(x['written_third'] for x in rows)),
                figured=dict(Counter(x['figure_third'] for x in rows)),
                notes_or_figure=dict(Counter(x['evidence'] for x in rows)))


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    rows,inputs=[],{}
    for archive in ('concerts','clavecin'):
        source=BANK/(archive+'.zip')
        with zipfile.ZipFile(source) as z:
            paths=sorted(p for p in z.namelist() if p.endswith('.harmonies.tsv') and EXCLUDE not in p)
            inputs[archive]=dict(sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                                 folder=z.namelist()[0].split('/')[0],movements=len(paths))
            for p in paths:
                rows.extend(audit(z,p))
    sets={'all':rows}
    sets['internal']=[r for r in rows if r['internal']]
    sets['terminal']=[r for r in rows if not r['internal']]
    sets['home_internal']=[r for r in sets['internal'] if r['local']=='i']
    sets['series']=[r for r in rows if r['continuing_series']]
    sets['series_home']=[r for r in sets['series'] if r['local']=='i']
    sets['series_less_ambiguous']=[r for r in sets['series'] if not r['possible_dominant']]
    stats={k:counts(v) for k,v in sets.items()}
    output=dict(sources=inputs,exclude=EXCLUDE,counts=stats,rows=rows)
    (OUT/'thirds.json').write_text(json.dumps(output,ensure_ascii=False,separators=(',',':'))+'\n')
    print(json.dumps(stats,indent=1))


if __name__=='__main__':
    main()
