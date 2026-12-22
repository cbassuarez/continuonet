"""Run in the standalone player with checks enabled. No corpus or audio bank is needed."""
import hashlib
import json
import numpy as np
import reader, boundary28, carry28, keyaudit, assess10, substitution15

REPEAT = dict(text='Bb2*3 | D3:6*1.5 Eb3*1.5 | G2*1.5 Eb3*1.5 | F3:54-53*3',
              finish='Bb2:53*3', key='Bb', meter=3, passes=7, bpm=94, seed=131011)

def check(p):
    blob = assess10.encode(p)
    ns, tm, q = keyaudit.decode(blob)
    assert not reader.approaches(p)
    assert keyaudit.scan(ns, tm, q)['passed']
    assert substitution15.verify(ns, tm, q, p['fingering']['assignments'])
    assert not p['counterpoint']['unprepared']
    assert not p['counterpoint']['parallels']
    return hashlib.sha256(blob).hexdigest(), ns, tm

def hearing():
    # Two unobserved lifts above the observation cut and a later new
    # attack are absent from the input, irrespective of intended duration.
    base = (48, 45, (0,4,7), (0,4,9), 1., 1., True, False, 1.)
    now = [(60, -.25, .60), (64, 0., .80), (67, .01, .32)]
    other = [(60, -.25, 1.30), (64, 0., .56), (67, .01, .32), (65, .65, .93)]
    x = boundary28.heard(*base, now)
    assert x == boundary28.heard(*base, other)
    assert x['available'] == [60,64]
    for row in carry28.weights().values():
        p = boundary28.law(row, x)
        assert p.shape == (4,) and np.isclose(p.sum(), 1) and p.min() > 0
        assert np.isclose(carry28.project(p, [60,64], [64])[1], p[2]+p[3])
    assert boundary28.heard(*base, [(60,0.,.3)]) is None

def run():
    hearing()
    def play(**kwargs):
        return reader.sustain(**REPEAT, rh_options=dict(school='couperin', **kwargs))
    full = play()
    other = play(mask28={16:8})
    a, x, t = check(full)
    b, y, s = check(other)
    assert a == '201932872c8d1f585ffec98e4686597a0c5e282b504607377389bcc5fde05f85'
    assert b == '1be8818d7d9c6de724ec871f3aa3953b3f3b3c253ac1389c8f9f23cd464ad038'
    r, q = (v['voicelines'][16]['carry28'] for v in (full,other))
    assert all(r[k] == q[k] for k in ('x','draw','original','before','free'))
    assert r['index'] == 14 and r['free'] == [67]
    assert len([z for z in r['before'] if z[0]<=11]) == 8
    assert [z for z in r['visible'] if z[0]!=8] == q['visible']
    assert r['keep'] == [] and q['keep'] == [67]
    assert r['at_edge'] == [] and q['at_edge'] == [67]
    assert all(v['history_verified'] and not v['refused'] for v in (r,q))
    def first(side):
        return min(set((a[side],a[2]) for a in x if a[3]==2)^
                   set((a[side],a[2]) for a in y if a[3]==2))
    assert first(1) == (28576,67) and first(0) == (28806,67)
    def prefix(notes,tempo):
        return (sorted((l,min(u,28576),m,h) for l,u,m,h in notes if l<28576),
                [(tick,d) for tick,d in tempo if tick<=28576])
    assert prefix(x,t) == prefix(y,s)
    short = dict(text='53 6 53 54 5#3 53', bass='D3 F3 G3 A2 A2 D3',key='Dm',bpm=58,seed=28701)
    excerpt, notes, _ = check(reader.sustain(**short))
    single=dict(text='C3:53*3',key='C',seed=20)
    control=reader.chains(**single,rh_options={'mobile24':True,'guard_approaches':True})
    assert check(control)[0] == check(reader.sustain(**single))[0]
    return dict(full=a,masked=b,short=excerpt,notes=[len(x),len(y),len(notes)],
                lift=first(1),attack=first(0),carry=[r['mass'][1],q['mass'][1]])
if __name__=='__main__':
    assert __debug__
    print(json.dumps(run(),indent=1))
