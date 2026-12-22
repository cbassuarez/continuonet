"""Independent, paired measurements. No training and no player imports."""
from collections import Counter, defaultdict, deque
from fractions import Fraction as Q
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile
import argparse
import json
import sys
from functools import lru_cache

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DATA = ROOT/'local/specials/divisions'
sys.path.insert(0, str(HERE.parent))
from cadence_source_tonal import keys, ADDITIONAL
from left.extract import segments, dcml_split, table

# LCM of exact duration/offset denominators including C. P. E. Bach's tuplets.
PPQ = 2882880


@lru_cache(None)
def ticks(value, factor=1):
    q = Q(value)*factor*PPQ
    assert q.denominator==1, value
    return int(q)

HANDEL = dict(sha256='5b2eabe05c1ef0a5f0299c8e296ada41c0b3eb3ee05e08013d3a241dbbec0bc2',
              revision='d3b42765e0d2457b6abb1bdb3e8dd622db61b084',doi='10.5281/zenodo.14996996')


def archives():
    d = json.loads((HERE.parent/'left/sources.json').read_text())['dcml']
    del d['couperin_concerts']
    d['handel_keyboard'] = HANDEL.copy()
    d['couperin_clavecin']['sha256'] = ADDITIONAL['couperin'][1]
    for name, ref in d.items():
        ref['url'] = f"https://github.com/DCMLab/{name}/tree/{ref['revision']}"
        ref['file'] = name+'.zip'
        yield name, ref


def notation(z, work, cnt):
    prefix = z.namelist()[0]
    notes, chords, bars, harm = [table(z,f'{prefix}{tag}/{work}.{tag}.tsv')
                                for tag in ('notes','chords','measures','harmonies')]
    group = dict(segments(bars))
    edges, start = {}, {}
    total = 0
    for r in bars:
        idx = int(r['mc'])
        start[idx] = total
        edges.setdefault(group[idx], total)
        total += ticks(r['act_dur'],4)
    for r in notes+chords+harm:
        if r.get('mc_onset') and r['mc']:
            # Decimal quarterbeat fields are rounded in the archive.
            r['_tick'] = start[int(r['mc'])]+ticks(r['mc_onset'],4)
            assert abs(r['_tick']/PPQ-float(Q(r['quarterbeats_all_endings'])))<.001, work
    if {n['staff'] for n in notes} != {'1','2'}:
        cnt['not_two_staves'] += 1
        return
    fname = prefix+'reviewed/'+work+'_reviewed.mscx'
    if fname not in z.namelist():
        fname = prefix+'MS3/'+work+'.mscx'
    staff = ET.fromstring(z.read(fname)).find('./Score/Staff[@id="1"]')
    if staff.find('.//Spanner[@type="Trill"]') is not None:
        cnt['spanning_trill_movement'] += 1
        return
    blocks = defaultdict(deque)
    for mc, bar in enumerate(staff.findall('Measure'),1):
        for v, layer in enumerate(bar.findall('voice'),1):
            blocks[mc,v].extend(layer.findall('Chord'))
    byid = defaultdict(list)
    heads = []
    for n in notes:
        byid[n['chord_id']].append(n)
        if n.get('gracenote'):
            continue
        t = n['_tick']
        heads.append((t,t+ticks(n['duration'],4),int(n['staff']),int(n['midi']),
                      n['tied'],n['name'],int(n['voice'])))
    arts, ornaments, unclear = [], [], []
    for c in chords:
        if c['event']!='Chord' or c['staff']!='1':
            continue
        v = int(c['voice'])
        t = c['_tick']
        xml = blocks[int(c['mc']),v].popleft()
        ns = byid[c['chord_id']]
        assert ns and sorted(int(n['midi']) for n in ns)==sorted(int(n.text) for n in xml.findall('Note/pitch'))
        signs = [a.text for a in xml.findall('Articulation/subtype')]
        assert (signs[-1] if signs else '')==c.get('articulation','')
        tag = next((e.tag for e in xml if e.tag.startswith('grace') or e.tag in
                    ('acciaccatura','appoggiatura')), '')
        assert tag==c.get('gracenote','')
        cnt['checked_chords'] += 1
        if xml.findtext('staffMove','0')!='0' or xml.find('small') is not None or xml.find(".//visible[.='0']") is not None:
            unclear.append(t)
        for s in signs:
            if s.startswith('ornament'):
                ornaments.append((t,v,s))
        if tag:
            ornaments.append((t,v,'grace'))
        else:
            fresh = [int(n['midi']) for n in ns if n['tied'] in ('','1')]
            if fresh:
                arts.append((t,v,tuple(fresh),t+ticks(c['duration'],4)))
    assert not any(blocks.values())
    return harm, group, edges, sorted(heads), sorted(arts), ornaments, unclear


def line_metrics(arts, ornaments, heads, t, pulse):
    start = t-2*pulse
    times = {s for s,v,ns,end in arts if start<s<t}
    runs = defaultdict(list)
    for s,v,ns,end in arts:
        if start<=s<t:
            runs[v].append((s,ns,end))
    longest, travel, turns = 0,0,0
    for part in runs.values():
        prev, size, distance, direction, changes = None,0,0,0,0
        for on, ns, end in part:
            if len(ns)!=1:
                prev = None
                continue
            n, = ns
            if prev is not None and prev[1]==on:
                d = n-prev[0]
                distance += abs(d)
                size = size+1 if 1<=abs(d)<=2 else 1
                changes += int(d*direction<0)
                direction = d
            else:
                distance, size, direction, changes = 0,1,0,0
            longest, travel, turns = max(longest,size),max(travel,distance),max(turns,changes)
            prev = n,end
    signs = [(s,v,a) for s,v,a in ornaments if start<=s<t]
    return dict(attacks=len(times), last_pulse=sum(s>t-pulse for s in times),
                run=longest, travel=travel, turns=turns,
                upper_mark=int(bool(signs)), sign=int(any(a!='grace' for s,v,a in signs)),
                grace=int(any(a=='grace' for s,v,a in signs)), sign_sites=len({(s,v) for s,v,a in signs}),
                on_arrival=int(any(s==t for s,v,a in ornaments)),
                bass_attacks=len({s for s,u,staff,m,tied,name,v in heads
                                  if staff==2 and start<s<t and tied in ('','1')}))


def arrival(heads, t):
    sounding = [n for n in heads if n[0]<=t<n[1]]
    low = min((n[3] for n in sounding),default=None)
    event = [n for n in sounding if n[3]==low]
    if len(event)!=1 or event[0][2]!=2:
        return
    h, = event
    while h[4] in ('0','-1'):
        prior = [n for n in heads if n[1]==h[0] and n[2:4]==h[2:4] and n[4] in ('0','1')]
        if len(prior)!=1:
            return
        h, = prior
    return h


def extract(z, name, work, group_id, cnt):
    raw = notation(z,work,cnt)
    if not raw:
        return
    harm, segments_here, edges, heads, arts, ornaments, unclear = raw
    times = Counter(r['_tick'] for r in harm)
    seen = set()
    for r in harm:
        label = r.get('cadence')
        if label not in ('HC','PAC','IAC'):
            continue
        cnt['marked_cadences'] += 1
        t = r['_tick']
        if times[t]>1 or not r['root'] or r['root']!=r['bass_note'] or r['localkey'] not in ('I','i'):
            cnt['ambiguous_inverted_or_other_region'] += 1
            continue
        home, local, _, _ = keys(r)
        pc = (home+(7 if label=='HC' else 0))%12
        if home!=local or (local+7*int(r['root']))%12!=pc:
            cnt['other_goal'] += 1
            continue
        bass = arrival(heads,t)
        if bass is None or bass[3]%12!=pc:
            cnt['bass_unconfirmed'] += 1
            continue
        n,d = map(int,r['timesig'].split('/'))
        pulse = ticks(12 if n>=6 and n%3==0 else 4,Q(1,d))
        left = edges[segments_here[int(r['mc'])]]
        if t-2*pulse<left or any(t-2*pulse<=v<=t for v in unclear):
            cnt['edge_or_staff_change'] += 1
            continue
        assert t not in seen
        seen.add(t)
        a = bass[0]
        prior = arrival(heads,a-1) if a else None
        diff = bass[3]-prior[3] if prior and a>left else None
        mi = diff==-1 and 'CDEFGAB'.index(prior[5][0])==('CDEFGAB'.index(bass[5][0])+1)%7
        anchored = None
        if a-2*pulse>=left and not any(a-2*pulse<=v<=a for v in unclear):
            anchored = line_metrics(arts,ornaments,heads,a,pulse)
        # A literal lower attack may precede the analyst's label.
        cnt['confirmed'] += 1
        yield dict(corpus=name,work=name+'/'+group_id,movement=work,meter=r['timesig'],
                   bar=r['mn'],mc=r['mc'],beat=r['mn_onset'],t=t,pulse=pulse,home=home,
                   cadence=label,quality=r['chord_type'][:1],figure=r['chord'],
                   bass=bass[5],bass_on=a,prior=prior[5] if prior else None,approach=diff,mi=mi,
                   duration=(a-prior[0])/pulse if prior and a>left else None,
                   sound=line_metrics(arts,ornaments,heads,t,pulse),at_bass=anchored,
                   marks=[(s-t,v,x) for s,v,x in ornaments if t-2*pulse<=s<=t])


def run(out, directory=None):
    out.mkdir(exist_ok=True,parents=True)
    by, rows = {}, []
    for name, meta in archives():
        base = directory or (ROOT/'local/specials/left' if name in ('bach_en_fr_suites','wf_bach_sonatas')
                             else ROOT/'local/pretrain/round-009/sources')
        path = base/meta['file']
        assert sha256(path.read_bytes()).hexdigest()==meta['sha256'], path
        counts = Counter()
        with ZipFile(path) as z:
            assert z.comment.decode()==meta['revision']
            for f in sorted(z.namelist()):
                if not f.endswith('.harmonies.tsv'):
                    continue
                work = Path(f).name.removesuffix('.harmonies.tsv')
                group, keep = ('HWV430d','ok') if name=='handel_keyboard' else dcml_split(name,work)
                if keep=='exclude':
                    continue
                counts['scores'] += 1
                rows.extend(extract(z,name,work,group,counts))
        print(name,counts,flush=True)
        by[name] = dict(source=meta,counts=counts)
    raw = ''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows).encode()
    (out/'keyboard.jsonl').write_bytes(raw)
    ledger = dict(sources=by,sha256=sha256(raw).hexdigest(),ppq=PPQ)
    (out/'editions.json').write_text(json.dumps(ledger,indent=2)+'\n')


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--out',type=Path,default=DATA)
    cli.add_argument('--archives',type=Path)
    args = cli.parse_args()
    run(args.out,args.archives)
