"""Compare real signed continuations of two practice snapshots, using one CPU.

.venv/bin/python -IB dev/practice/second_stream.py
"""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from inside_catalog import FLAGS, OUT as CATALOG, groups

OUT = CATALOG.parents[1]/'second/stream'
EPS = 1e-8


def inputs():
    from bow_windows import CASES
    for case, (text, meter, bpm, _, _) in CASES.items():
        for seed in (96131, 96144):
            yield case, text, meter, bpm, seed, []
    # Earlier long-note control. A closing upper return can lose its support.
    yield 'whole', *CASES['whole'][:3], 96146, []
    # Original exercises. Silence over the last written bass makes the preceding
    # two-course hand the one carried through the transport boundary.
    for seed in (96149, 96171):
        yield 'cut', 'E3:6*4 | G2:7*2 C3*2', 4, 60, seed, [2]


def near(a,b):
    assert abs(a-b) < EPS, (a,b)


def physical(result, prior, hand, cut):
    grips = result['trace']['grips']
    incoming = prior.get('viol')
    plane = lambda shape: sum(course for course,fret in shape)/len(shape)
    exits = []
    for g, notes in zip(grips, groups(result), strict=True):
        shape = g['shape']
        if incoming:
            last = incoming['shape']
            active = last[:1] if incoming.get('singleExit') else last
            near(g['crossing_s'], .016*abs(plane(active)-plane(shape)))
        else:
            near(g['crossing_s'], 0.)
        stroke = g['strokes'][-1]
        near(g['until'],stroke['off'])
        near(stroke['position'][1]-stroke['position'][0],
             (stroke['off']-stroke['on'])*stroke['direction']*stroke['speed_m_s'])
        if 'upperExit' in g:
            when = g['upperExit']
            assert len(shape)==2 and not g['division'] and not g['slur']
            lower, upper = ([n for n in notes if (n[3]>>1)&7 == course] for course,_ in shape)
            near(upper[-1][2],when)
            near(lower[-1][2],stroke['off'])
            assert stroke['on'] < when < stroke['off'] and lower[-1][1] < when
            assert upper[-1][0] == g['pitches'][1]
            exits.append(dict(event=g['event'], key=upper[-1][0], time=when, until=stroke['off']))
        incoming = dict(shape=shape, singleExit='upperExit' in g)
    state = hand['viol']
    assert state['shape'] == hand['shape'] == incoming['shape']
    assert bool(state.get('singleExit')) == incoming['singleExit']
    assert state['direction'] == stroke['direction'] == hand['bow']
    near(state['pos'],stroke['position'][1])
    near(state['speed'],stroke['speed_m_s'])
    near(state['idle'],cut-grips[-1]['until'])
    return exits


def issue(api, cfg, enabled):
    strings = api['string_player']
    project = strings.project
    observation = {}
    incoming = cfg['continuation']['after']
    expected = incoming['body']['stringHand'] if incoming else {}

    def observe(c, result, kind, prior, **kw):
        assert kind=='viol' and prior==expected
        assert bool(kw.get('second')) == enabled
        assert kw['bow_rhythm'] and kw['interior'] is api['inside_return'].refine
        assert not observation
        observation['keyboard'] = deepcopy(result)
        hand = project(c,result,kind,prior,**kw)
        observation['hand'] = json.loads(json.dumps(hand,allow_nan=False))
        return hand

    request = json.dumps(cfg,allow_nan=False)
    with patch.object(strings,'project',observe):
        result = json.loads(api['realize'](request))
    assert 'error' not in result, result.get('error')
    assert result['seed'] == cfg['seed']
    assert result['sha256'] == strings.fingerprint([result['notes'],result['bass'],result['length']])
    if incoming:
        # Reissue using a fresh decode of the complete signed predecessor.
        assert json.loads(api['realize'](request)) == result
    join = result['join29']
    after = join['after']
    closed = cfg['continuation']['keep'] is None
    assert join['before'] == (incoming and incoming['digest'])
    assert after['body']['closed'] == closed and 0<=join['pause_ms']<=80
    assert after['digest'] == strings.fingerprint(after['body'])
    keyboard = observation['keyboard']
    body = deepcopy(after['body'])
    hand = observation['hand']
    if closed:
        assert 'stringHand' not in body
    else:
        assert body.pop('stringHand') == hand and hand['kind']=='viol'
    assert keyboard['join29']['after']['body'] == body
    assert result['trace']['proposalSHA256'] == keyboard['sha256']
    assert result['bass']==keyboard['bass'] and result['length']==keyboard['length']
    grips = result['trace']['grips']
    assert [g['event'] for g in grips] == [i for i in range(3) if i not in cfg['silent']]
    cut = result['length'] if closed else result['bass'][3]
    assert all(0<=a<b<=cut+EPS for m,a,b,t in result['notes'])
    exits = physical(result,expected,hand,cut)
    # Keep proposal support for each *issued* final return. It need not be
    # available at the very instant the upper course first starts sounding.
    rejoins = []
    for g, notes in zip(grips, groups(result), strict=True):
        if not g['division'] or g['division']['kind'] != 'rejoin':
            continue
        upper = g['pitches'][1]
        restored, = [n for n in notes if n[0]==upper and n[3]&64
                      and n[1]!=g.get('interior',{}).get('back')]
        _, on, off, _ = restored
        support = max([0.] + [min(off,y)-max(on,x) for m,x,y,_ in keyboard['notes']
                              if m%12==upper%12])
        rejoins.append(dict(event=g['event'],note=restored,support=support))
    return result, dict(hand=hand, exits=exits, proposal=keyboard['sha256'],
                        rejoins=rejoins,
                        origin=grips[0]['crossing_s'], keyboardBody=strings.fingerprint(body),
                        digest=after['digest'], before=join['before'], pause=join['pause_ms'],
                        closed=closed, signedSingle=not closed and bool(hand['viol'].get('singleExit')),
                        interior=sum('interior' in g for g in grips), sha256=result['sha256'])


def run(enabled):
    flags = dict(FLAGS, INSIDE=1, SECOND=int(enabled))
    for k,v in flags.items():
        os.environ['CONTINUONET_'+k] = str(v)
    import preview, form_test
    files, meta = preview.snapshot()
    assert preview.SECOND==enabled and meta['checkpoint'].startswith('4f134d4cd3f6')
    with patch.object(preview,'snapshot',return_value=(files,meta)):
        api = form_test.bridge('viol')
    rows = []
    for name,text,meter,bpm,seed,silent in inputs():
        previous = None
        for turn in range(3):
            closed = turn==2
            spec = dict(text=text, meter=meter, bpm=bpm, seed=seed, key='C', instrument='viol',
                        style='air', school='diruta', timing='micro', closing='italian', passes=1,
                        tries=4, florid=1, silent=silent if not closed else [],
                        continuation=dict(keep=None if closed else 3,after=previous))
            if not closed:
                spec['finish'] = text.partition('|')[0].strip()
            try:
                result, receipt = issue(api,spec,enabled)
            except Exception as err:
                err.add_note(str((name,seed,turn,enabled)))
                raise
            previous = result['join29']['after']
            rows.append(dict(case=name,seed=seed,turn=turn,**receipt,
                             bass=result['bass'],length=result['length'],notes=result['notes'],
                             grips=result['trace']['grips']))
    return dict(session=meta['session'],checkpoint=meta['checkpoint'],flags=flags,rows=rows)


def compare(plain,trial):
    assert plain['session']!=trial['session'] and plain['checkpoint']==trial['checkpoint']
    old = json.loads((CATALOG.parent/'continuations.json').read_text())
    assert old['session'].startswith('9af505def9f2')
    ident = lambda item:(item['case'],item['seed'],item['turn'])
    reference = {ident(row):row for row in old['rows']}
    rows = []
    for a,b in zip(plain['rows'],trial['rows'],strict=True):
        key = ident(a)
        assert key==ident(b)
        for field in ('bass','length','proposal','keyboardBody','pause','closed','interior'):
            assert a[field]==b[field], (key,field)
        assert not a['exits']
        # Only a refused final upper re-entry can disappear in these scores.
        # Reconstruct the exact schedule from its original lower and upper
        # contacts, including all tag bits, register, releases and bow turns.
        expected = a['notes'].copy()
        removed = []
        for exit in b['exits']:
            lost, = [r for r in a['rejoins'] if r['event']==exit['event']]
            assert lost['note'][0]==exit['key'] and lost['note'][1]>exit['time']
            assert lost['support']<.030-1e-9
            expected.remove(lost['note'])
            removed.append(lost)
        assert expected==b['notes']
        assert all(r['support']>=.030-1e-9 for r in b['rejoins'])
        assert [(g['shape'],g['fingers'],g.get('interior')) for g in a['grips']]==[
            (g['shape'],g['fingers'],g.get('interior')) for g in b['grips']]
        assert (a['notes']==b['notes']) == (a['sha256']==b['sha256'])
        assert (a['digest']==b['digest']) == (a['closed'] or a['hand']==b['hand'])
        if key in reference:
            expected=reference[key]
            assert a['digest']==expected['digest'] and a['pause']==expected['pause']
            assert bool(a['interior'])==bool(expected['interior'])
        changed = [k for k in a['hand']['viol'].keys()|b['hand']['viol'].keys()
                   if a['hand']['viol'].get(k)!=b['hand']['viol'].get(k)]
        assert changed == (['singleExit'] if b['signedSingle'] else [])
        assert b['signedSingle'] == (key[0]=='cut' and not b['closed'])
        if key[0]=='cut' and key[2]:
            near(b['origin']-a['origin'],.008)
        rows.append(dict(case=key[0],seed=key[1],turn=key[2],matchesOld=key in reference,
                         closed=b['closed'],inside=b['interior'],exits=b['exits'],removed=removed,
                         signedSingle=b['signedSingle'],differentBow=sorted(changed),
                         plainCrossing=a['origin'],trialCrossing=b['origin'],
                         changedWire=a['sha256']!=b['sha256'],changedHand=a['hand']!=b['hand'],
                         changedDigest=a['digest']!=b['digest'],pause=b['pause']))
    assert len(rows)==21 and sum(r['matchesOld'] for r in rows)==len(reference)==12
    assert any(r['exits'] and r['closed'] for r in rows)
    assert any(r['signedSingle'] for r in rows)
    assert any(r['trialCrossing']!=r['plainCrossing'] and r['turn'] for r in rows)
    return rows


def main():
    pair = []
    for mode in ('plain','trial'):
        wire = subprocess.check_output([sys.executable,'-IB',str(Path(__file__).resolve()),'--issue',mode],
                                       cwd=HERE.parents[1],text=True)
        pair.append(json.loads(wire))
    rows = compare(*pair)
    signature = '-'.join([r['session'][:12] for r in pair]+[sha256(Path(__file__).read_bytes()).hexdigest()[:10]])
    folder = OUT/signature
    folder.mkdir(parents=True,exist_ok=True)
    for mode,source in zip(('plain','trial'),pair):
        (folder/(mode+'.json')).write_text(json.dumps(source,indent=1)+'\n')
    report=dict(plain=pair[0]['session'],trial=pair[1]['session'],checkpoint=pair[0]['checkpoint'],rows=rows)
    (folder/'report.json').write_text(json.dumps(report,indent=1)+'\n')
    print(folder)
    for row in rows:
        print(row['case'], row['seed'], row['turn'], 'exits',len(row['exits']),
              'signed single',row['signedSingle'],'changed hand',row['differentBow'],
              'crossing',row['plainCrossing'],row['trialCrossing'])


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Use assertions')
    for key in ('OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS','OMP_NUM_THREADS'):
        os.environ[key]='1'
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--issue',choices=('plain','trial'))
    mode=parser.parse_args().issue
    if mode:
        print(json.dumps(run(mode=='trial'),allow_nan=False))
    else:
        main()
