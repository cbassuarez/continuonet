"""Independent synthetic controls and one fresh R023 replay. No deployment or listening."""
from copy import deepcopy
from pathlib import Path
import json
import math
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import panel
import physical24 as phy


def fixture(right, bass, tempo, fingers=None):
    import substitution15
    anchors = [a for a,b,m,h in bass]
    assert anchors == [a for a,period in tempo]
    notes = sorted(bass + right)
    if fingers is None:
        witness = substitution15.solve(notes,tempo,960)
        assert witness['passed'], witness
    else:
        witness = dict(assignments=[dict(tick=a,end=b,pitch=m,track=h,hand='R' if h==2 else 'L',finger=f)
                for (a,b,m,h), f in zip(notes,fingers,strict=True)])
    def where(t):
        return max(i for i,a in enumerate(anchors) if a<=t)
    p = dict(bass=[[m,a/960,1,1] for a,b,m,h in bass],
             trajectory=[dict(mpb=period) for t,period in tempo], fingering=witness,
             actions=[dict(m=m,on=a/960,end=b/960,hand='R' if h==2 else 'L',
                           kind='place' if h==2 else 'bass', bass=h==0,i=where(a),event=where(a))
                      for a,b,m,h in reversed(notes)],
             structure=[dict(b=m,t=a/960,d=(anchors[i+1]-a)/960 if i+1<len(anchors) else 1,
                             event=i,part=0,text='_',must=[],voicing=[60,64,67])
                        for i,(a,b,m,h) in enumerate(bass)])
    return p, (notes,tempo,960)


def reject(fn, message):
    try:
        fn()
    except ValueError as exc:
        assert message in str(exc), str(exc)
    else:
        raise AssertionError('Expected rejection of ' + message)


def run():
    import reader, keyaudit, substitution15, fingers15
    bass = [(0,600,48,0),(960,1840,50,0)]
    steady = [(0,500000),(960,500000)]
    common = [(0,900,60,2),(0,900,67,2),(960,1760,62,2),(960,1750,69,2)]
    held = [(0,1810,64,2)]
    p, decoded = fixture(common+held,bass,steady)
    original = deepcopy(p)
    a = phy.analyze(p,decoded,clauses=[1])
    assert p == original
    assert a['joins'][0]['R']['continuing_inner'] == [64]
    assert a['joins'][0]['R']['gap_ms'] < 0
    assert not a['joins'][0]['R']['breath']
    assert phy.guard(a,a,1,strict=True)['passed']
    retrigger = [(0,800,64,2),(960,1810,64,2)]
    b = phy.analyze(*fixture(common+retrigger,bass,steady),clauses=[1])
    assert b['joins'][0]['R']['reattacked'] == [64]
    assert b['joins'][0]['R']['continuing_inner'] == []
    assert 'held_key' in phy.guard(a,b,1)['errors']
    assert 'earlier_attack' not in phy.guard(a,b,1)['errors']
    bad = deepcopy(p)
    bad['fingering']['assignments'][0]['finger'] = 0
    reject(lambda:phy.analyze(bad,decoded),'finger')
    bad = deepcopy(p)
    bad['actions'][0]['m'] += 1
    reject(lambda:phy.analyze(bad,decoded),'Action')
    reject(lambda:phy.analyze(p,(decoded[0],[(0,500000),(960,500001)],960)),'clock')
    reject(lambda:phy.analyze(p,decoded,clauses=[0]),'clause')
    reject(lambda:phy.analyze(p,decoded,white_key_mm=float('nan')),'width')
    reject(lambda:phy.analyze(p,(decoded[0]+decoded[0][:1],steady,960)),'Duplicate')

    # A genuine 4–3 across a second articulation of the same bass.
    two = [(0,750,48,0),(960,1830,48,0)]
    p, decoded = fixture([(0,960,65,2),(960,1810,64,2)],two,steady)
    p['structure'][0]['voicing'] = [60,65,67]
    p['counterpoint'] = dict(required_motion=[[0,1,5,4,1]])
    p['structure'][0]['must'] = [5]
    prime = phy.analyze(p,decoded,clauses=[1])
    assert prime['joins'][0]['obligations'][0]['exact']
    p1,d1 = fixture([(0,960,65,2),(960,1810,67,2)],two,steady)
    p1.update(counterpoint=p['counterpoint'],structure=p['structure'])
    bad = phy.analyze(p1,d1,clauses=[1])
    assert 'obligation' in phy.guard(prime,bad,1)['errors']

    # A tempo change halfway through a flight. Direct integer integration
    # is independent of the observer's clock and includes both tempo regions.
    tempo = [(0,500000),(960,1000000)]
    p, decoded = fixture([(0,480,60,2),(1500,1800,67,2)],bass,tempo,[2,3,3,2])
    result = phy.analyze(p,decoded,white_key_mm=21.5,clauses=[1])
    s = next(n for n in result['contacts'] if n['pitch']==67)['segments'][0]
    gap = (480*500000 + 540*1000000)/(960*1000)
    assert gap==812.5==s['gap_ms'] and s['travel_keys']==4.
    assert s['travel_mm']==86. and math.isclose(s['minimum_speed_mm_s'],86000/gap)
    assert s['margin_ms']==gap-64
    # Same MIDI, different valid past fingering. The online guard vetoes it.
    p2,d2 = fixture([(0,480,60,2),(1500,1800,67,2)],bass,tempo,[4,3,3,2])
    alt = phy.analyze(p2,d2,white_key_mm=21.5,clauses=[1])
    assert phy.guard(result,alt,1)['passed']
    assert 'earlier_finger' in phy.guard(result,alt,1,strict=True)['errors']

    # Legal single-key grips in isolation. No complete mirrored assignment.
    for start,stop,h in ((60,84,2),(60,36,0)):
        notes=[(0,948,start,h),(960,1910,stop,h)]
        assert all(fingers15.solve([v],steady,960)['passed'] for v in notes)
        assert not substitution15.solve(notes,steady,960)['passed']
    # The substitution15 unit fixture supplies an independently checked
    # exchange. Place a bass cut deliberately inside the dual occupation.
    right = [(33360,33600,70,2),(33425,33570,67,2),(33600,34445,69,2),
             (33600,34560,73,2),(33622,34382,64,2),(34560,39360,74,2),
             (34586,36943,65,2),(34620,36846,62,2)]
    assert not fingers15.solve(right,[(0,740000)],960)['passed']
    trial = substitution15.solve(right,[(0,740000)],960)
    change, = [r['transfer'] for r in trial['assignments'] if 'transfer' in r]
    cut = (change['start'] + change['end']) // 2
    p3,d3 = fixture(right,[(0,cut-300,40,0),(cut,39000,43,0)],[(0,740000),(cut,740000)])
    tr = phy.analyze(p3,d3,clauses=[1])
    c, = [r for r in tr['contacts'] if r['transfer']]
    assert c['pitch']==73 and len(c['segments'])==2
    assert c['transfer']['fingers']==[5,4] and 35<=c['transfer']['overlap_ms']<=45
    assert c['action'] in tr['joins'][0]['R']['transfers_at_cut']
    assert set(tr['joins'][0]['R']['busy_before']) >= {4,5}
    assert sum(1 for r in tr['contacts'] if r['pitch']==73)==1
    broken = deepcopy(p3)
    owner = next(n for n in broken['fingering']['assignments'] if 'transfer' in n)
    owner['transfer']['end'] += 1
    reject(lambda:phy.analyze(broken,d3),'finger')

    # Check a real witness against reordered action and assignment lists.
    fresh = dict(text='G2*3 | E3*3 | A2*3 | D3:54-53*3', key='G',
                 meter=3, bpm=84, passes=2, finish='G2*3')
    # The first probe was declined by the unaltered player. Preserve the
    # negative case separately from the independent successful replay.
    try:
        reader.chains(**fresh, seed=24209)
    except reader.NoReading as exc:
        declined = exc.args[-1][-1]['stage']
        assert declined == 'coverage'
    else:
        raise AssertionError('Expected the archive to decline weak figure coverage')
    p = reader.chains(**fresh, seed=24210)
    raw = reader.verified23(p)
    d = keyaudit.decode(raw)
    first = phy.analyze(p,d,clauses=[4])
    q = deepcopy(p)
    q['round024'] = q.pop('round023')
    q['fingering']['assignments'].reverse()
    second = phy.analyze(q,d,clauses=[4])
    assert first == second
    q['actions'].reverse()
    reordered = phy.analyze(q,d,clauses=[4])
    assert [x['pitch'] for x in reordered['contacts']] == [a['m'] for a in q['actions']]
    assert phy.guard(first,reordered,4,strict=True)['passed']
    assert reader.verified23(p) == raw
    return dict(passed=True, signed_overlap=a['joins'][0]['R']['gap_ms'],
                changing_tempo_gap_ms=gap, transfer_ms=c['transfer']['overlap_ms'],
                transfer_fingers=c['transfer']['fingers'], native=p['round023']['sha256'],
                native_contacts=len(first['contacts']), native_repeat=4,
                declined_24209=declined, replay_seed=24210)


if __name__ == '__main__':
    if sys.argv[1:] == ['--inside']:
        sys.path.insert(0,str(Path.cwd()))
        print(json.dumps(run(), allow_nan=False))
    else:
        result = panel.isolated(study='check')
        (panel.HERE/'checks.json').write_text(json.dumps(result, indent=1, allow_nan=False)+'\n')
        print(result)
