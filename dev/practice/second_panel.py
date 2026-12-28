"""Compare the second-course policy against issued INSIDE readings, offline.

.venv/bin/python -IB dev/practice/second_panel.py --baseline
.venv/bin/python -IB dev/practice/second_panel.py

Replay only the viol projection of each recorded keyboard offer. No fit,
browser, rerender or new keyboard inference. Missing support is time with
no sounding keyboard proposal of the same pitch class in any octave.
"""
import argparse
from collections import Counter, defaultdict
from copy import deepcopy
from hashlib import sha256
import gzip
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from inside_catalog import FLAGS, OUT as CACHE, groups, score

ROOT = HERE.parents[1]
OUT = ROOT/'local/instrument_practice/second/panel'
EPS = 1.e-9
EXPECTED = dict(catalog=39, forms=17, exercise=160, mask=12, repeat=2)
PIN = '9af505def9f21c73889db3396d6d067ca532d7cc8330d81f796f85a35cf6f093'


def digest(b):
    return sha256(b).hexdigest()


def normalized(value):
    return json.loads(json.dumps(value, allow_nan=False))


def mount(baseline):
    flags = dict(FLAGS, INSIDE=1, SECOND=int(not baseline))
    for key, value in flags.items():
        os.environ['CONTINUONET_'+key] = str(value)
    import form_test, preview
    files, info = preview.snapshot()
    with patch.object(preview, 'snapshot', return_value=(files, info)):
        api = form_test.bridge('viol')
    reference = json.loads((CACHE/'trial.json').read_text())
    assert reference['session'] == PIN and reference['flags'] == dict(FLAGS, INSIDE=1)
    assert info['checkpoint'] == reference['checkpoint']
    assert preview.INSIDE and bool(getattr(preview, 'SECOND', False)) == (not baseline)
    assert baseline or 'second_course' in api
    hashes = {k:digest(v) for k,v in files.items()}
    for name in ('string_player', 'inside_return') + (() if baseline else ('second_course',)):
        assert digest(Path(api[name].__file__).read_bytes()) == hashes['practice/'+name+'.py']
    changed = sorted(k for k in hashes.keys() | reference['files'].keys()
                     if hashes.get(k) != reference['files'].get(k))
    return api, dict(session=info['session'], checkpoint=info['checkpoint'], flags=flags,
                     reference=PIN, changedFiles=changed, manifest=hashes,
                     cachedSHA256=digest((CACHE/'trial.jsonl.gz').read_bytes()),
                     auditSHA256=digest(Path(__file__).read_bytes()))


def replay(api, cached, baseline):
    # Raw offers may be modified on acceptance. Record the result immediately.
    # A temporary trial can call play more than once. The last successful
    # call per clock start supplies the outgoing hand, checked against the grip.
    strings = api['string_player']
    gesture = strings.viol_gesture
    ornament, play, render = strings.ornament, gesture.play, strings._project
    offers, calls, renders = [], [], []

    def observe(c, item, *args, **kw):
        record = dict(schedule=item, hand=None)
        renders.append(record)
        start, offset = len(calls), len(offers)
        try:
            record['hand'] = render(c, item, *args, **kw)
            return record['hand']
        finally:
            record.update(calls=calls[start:], offers=offers[offset:])

    def attempt(*args, **kw):
        value = ornament(*args, **kw)
        offers.append(deepcopy(value))
        return value

    def stroke(grip, start, span, state=None, **kw):
        prior = deepcopy(state)
        result = play(grip, start, span, state, **kw)
        calls.append(dict(start=start, prior=prior, lift=kw.get('lift'), after=result[2]))
        return result

    spec = deepcopy(cached['spec'])
    result = deepcopy(cached['source'])
    assert result['sha256'] == cached['result']['trace']['proposalSHA256']
    options = dict(bow_rhythm=True, interior=api['inside_return'].refine)
    if not baseline:
        options['second'] = api['second_course'].project
    with patch.object(strings, '_project', observe), patch.object(strings, 'ornament', attempt), \
            patch.object(gesture, 'play', stroke):
        final = strings.project(spec, result, 'viol', {}, **options)
    assert spec == cached['spec']
    assert result['trace']['proposalSHA256'] == cached['source']['sha256']
    assert result['sha256'] == strings.fingerprint([result['notes'], result['bass'], result['length']])
    # Rejecting the second render leaves it as the last observed call. Only
    # the published schedule and returned hand identify the chosen render.
    selected, = [i for i,r in enumerate(renders)
                 if r['hand'] is final and r['schedule']['notes'] is result['notes']
                 and r['schedule']['trace'] is result['trace']]
    issued = renders[selected]
    new = normalized(dict(result=result, hand=final, offers=issued['offers'], calls=issued['calls']))
    if baseline:
        for key, value in new.items():
            assert cached[key] == value, key
    return dict(**new, selected=selected, renders=len(renders),
                renderHashes=[r['schedule']['sha256'] if r['hand'] is not None else None for r in renders])


def union(notes, pc):
    windows = []
    for m,a,b,_ in sorted(notes, key=lambda n:n[1]):
        if m % 12 != pc:
            continue
        if windows and a <= windows[-1][1]+EPS:
            windows[-1][1] = max(windows[-1][1], b)
        else:
            windows.append([a,b])
    return windows


def contact(kind, note, windows):
    m, a, b, tag = note
    pos, gaps = a, []
    for x, y in windows:
        if x >= b-EPS:
            break
        if y <= pos+EPS:
            continue
        if x > pos+EPS:
            gaps.append((pos, x))
        pos = min(y, b)
        if pos >= b-EPS:
            break
    if pos < b-EPS:
        gaps.append((pos, b))
    missing = sum(y-x for x,y in gaps)
    return dict(kind=kind, pitch=m, on=a, off=b, seconds=b-a, missing=missing, gaps=gaps,
                longest=max((y-x for x,y in gaps), default=0.),
                onset=any(x<=a+EPS and y>a+EPS for x,y in windows),
                any30=any(min(y,b)-max(x,a)>=.030-EPS for x,y in windows),
                supported30=any(x<=a+EPS and y+EPS>=a+.030 for x,y in windows))


def upper(g, group, windows):
    if len(g['shape']) == 1:
        return []
    pitch = g['pitches'][1]
    high = [n for n in group if (n[3]>>1)&7 == g['shape'][1][0]]
    assert high and all(n[0] == pitch for n in high)
    data = []
    for i, note in enumerate(high):
        kind = 'initial' if not i else 'reversal'
        if note[3]&64:
            kind = 'inside' if note[1] == g.get('interior', {}).get('back') else 'final'
        data.append(contact(kind, note, windows[pitch%12]))
    return data


def classify(c):
    none = c['seconds']-c['missing'] <= EPS
    return Counter(contacts=1, seconds=c['seconds'], missing=c['missing'],
                   noSupport=int(none), noSupportSeconds=c['seconds'] if none else 0.,
                   underHalf=int(c['missing'] > c['seconds']/2+EPS),
                   under30=int(not c['any30']),
                   atOnset=int(c['onset']), at30=int(c['supported30']),
                   gap125=int(c['longest'] >= .125-EPS), gap250=int(c['longest'] >= .25-EPS),
                   gap500=int(c['longest'] >= .5-EPS), gap1s=int(c['longest'] >= 1-EPS))


def summarize(contacts, totals):
    if not contacts:
        return
    time = sum(c['seconds'] for c in contacts)
    missing = sum(c['missing'] for c in contacts)
    totals['all'].update(grips=1, weakGrip=int(missing>time/2+EPS),
                         emptyGrip=int(missing>=time-EPS))
    for c in contacts:
        stats = classify(c)
        for key in ('all', c['kind']):
            totals[key].update(stats)
            totals[key]['maxGap'] = max(totals[key]['maxGap'], c['longest'])


def compare(one, two, panel):
    from hands import fingering, pitches, reachable
    prev, now = one['result'], two['result']
    spec = one['spec']
    assert prev['bass'] == now['bass'] and prev['length'] == now['length']
    assert prev['seed'] == now['seed'] and prev.get('join29') == now.get('join29')
    a, b = prev['trace'], now['trace']
    sections = a.get('sections', [])
    assert [s['label'] for s in sections] == spec.get('form', {}).get('order', [])
    order = lambda seq: [{k:v for k,v in s.items() if k!='bowReturn'} for s in seq]
    assert order(sections) == order(b.get('sections', []))
    old = {c['start']:c for c in one['calls']}
    new = {c['start']:c for c in two['calls']}
    assert set(new) == set(old) == {g['at'] for g in a['grips']}
    _, slots, body = score(spec)
    windows = [union(one['source']['notes'], pc) for pc in range(12)]
    same = prev['sha256'] == now['sha256']
    assert same == (prev['notes'] == now['notes'])
    stats = Counter(readings=1, unchangedHash=int(same), unchangedOffers=int(one['offers']==two['offers']),
                    renders=two['renders'], rerendered=int(two['renders']>1),
                    keptOriginal=int(two['renders']>1 and two['selected']==0),
                    selectedVariant=int(two['selected']>0),
                    sameDraws=int([bool(x) for x in one['offers']]==[bool(x) for x in two['offers']]),
                    rejoinOffersBefore=sum(bool(x and x['kind']=='rejoin') for x in one['offers']),
                    rejoinOffersAfter=sum(bool(x and x['kind']=='rejoin') for x in two['offers']),
                    notesBefore=len(prev['notes']), notesAfter=len(now['notes']),
                    attemptsBefore=len(one['calls']), attemptsAfter=len(two['calls']),
                    offeredBefore=sum(bool(x) for x in one['offers']),
                    offeredAfter=sum(bool(x) for x in two['offers']),
                    offerCallsBefore=len(one['offers']), offerCallsAfter=len(two['offers']),
                    sections=len(sections), repeats=sum(s['previous']>0 for s in sections),
                    changedReturnTrace=int(sections!=b.get('sections', [])),
                    changedFinalHand=int(one['hand']!=two['hand']),
                    changedEndBow=int(one['hand']['viol']!=two['hand']['viol']))
    details = []
    previousShapeChanged = previousStrokeChanged = False
    for g,h,x,y in zip(a['grips'], b['grips'], groups(prev), groups(now), strict=True):
        i,j,t = g['event'],g['part'],g['at']
        assert (i,j,t) == (h['event'], h['part'], h['at'])
        assert old[t]['after']['shape'] == g['shape'] and new[t]['after']['shape'] == h['shape']
        ix, slot = slots[i][j]
        sec = next((s for s in sections if s['first']<=i<s['stop']), None)
        masked = ix in spec.get('light', []) or any(
            event == i and lo <= j/len(slots[i]) < hi for event,lo,hi,_ in spec.get('hands', []))
        assert h['written'] == slot.b and h['pitches'][0]%12 == slot.b%12
        shape = tuple(map(tuple, h['shape']))
        assert reachable('viol',shape) and list(fingering(shape))==h['fingers']
        assert pitches('viol',shape)==h['pitches']
        before, after = upper(g,x,windows), upper(h,y,windows)
        for side, data in [('before',before), ('after',after)]:
            summarize(data,panel[side])
            if sec and sec['previous']:
                summarize(data,panel[side+'Repeat'])
        oldFinal = next((r for r in before if r['kind']=='final'),None)
        newFinal = next((r for r in after if r['kind']=='final'),None)
        if oldFinal:
            suffix = 'Unsupported' if oldFinal['seconds']-oldFinal['missing']<=EPS else 'Supported'
            if newFinal:
                how = 'Still' if newFinal['pitch']==oldFinal['pitch'] else 'Replaced'
            else:
                how = 'RemovedReturn' if after else 'DroppedDouble'
            stats['final'+suffix+how] += 1
        elif newFinal:
            stats['newFinal'] += 1
        held = bool(h.get('heldUpper'))
        if held:
            assert after and not newFinal
            stats.update(heldUpper=1, heldSameShape=int(g['shape']==h['shape']),
                         heldAfterNoSupport=int(bool(oldFinal and oldFinal['seconds']-oldFinal['missing']<=EPS)),
                         heldMissingDelta=sum(r['missing'] for r in after)-sum(r['missing'] for r in before))
        stats.update(grips=1, doublesBefore=int(bool(before)), doublesAfter=int(bool(after)),
                     removedDouble=int(bool(before) and not after), addedDouble=int(bool(after) and not before),
                     changedExplicit=int(g['pitches']!=h['pitches'] and bool(slot.must)),
                     changedMulti=int(x!=y and len(slots[i])>1), changedMask=int(masked and x!=y),
                     changedOff=int(x!=y and spec['florid']==0),
                     changedFinal=int(x!=y and (i+1==len(slots) or i>=body)),
                     changedStrainEnd=int(x!=y and bool(sec and i+1==sec['stop'])),
                     priorDivisions=int(bool(g['division'])), divisions=int(bool(h['division'])),
                     insideBefore=int(bool(g.get('interior'))), insideAfter=int(bool(h.get('interior'))),
                     echoes=int(bool(g.get('echo'))), receipts=int('second' in h),
                     changedOldInside=int(bool(g.get('interior')) and g['interior']!=h.get('interior')),
                     changedWhileRepeated=int(bool(sec and sec['previous']) and x!=y),
                     figureMiss=int(bool(after) and h['pitches'][1]%12 not in slot.pcs))
        lower = lambda notes,q:[n for n in notes if (n[3]>>1)&7==q['shape'][0][0]]
        low, newlow = lower(x,g), lower(y,h)
        timing = lambda ns: [(v[1],v[2]) for v in ns]
        direction = lambda ns: [v[3]&1 for v in ns]
        shift = newlow[0][1]-low[0][1]
        stats.update(firstEarlier=int(shift < -EPS), firstLater=int(shift > EPS),
                     firstEarlierSeconds=max(0.,-shift), firstLaterSeconds=max(0.,shift))
        diffs = dict(shape=g['shape']!=h['shape'], fingers=g['fingers']!=h['fingers'],
                     pitch=g['pitches']!=h['pitches'], size=len(g['shape'])!=len(h['shape']),
                     lowerPitch=g['pitches'][0]!=h['pitches'][0],
                     lowerShape=g['shape'][0]!=h['shape'][0], lowerWire=low!=newlow,
                     lowerTiming=timing(low)!=timing(newlow), lowerDirection=direction(low)!=direction(newlow),
                     firstBow=bool((low[0][3]^newlow[0][3])&1), lowerCount=len(low)!=len(newlow),
                     echo=g.get('echo')!=h.get('echo'), echoWire=bool(g.get('echo')) and x!=y,
                     tasto=g.get('overFingerboard')!=h.get('overFingerboard'),
                     stroke=g['strokes']!=h['strokes'], slur=g['slur']!=h['slur'],
                     division=g['division']!=h['division'], interior=g.get('interior')!=h.get('interior'),
                     incoming=old[t]['prior']!=new[t]['prior'], outgoing=old[t]['after']!=new[t]['after'],
                     note=x!=y, nextShape=previousShapeChanged and g['shape']!=h['shape'],
                     nextHand=previousShapeChanged and old[t]['prior']!=new[t]['prior'],
                     nextAfterStroke=previousStrokeChanged and x!=y,
                     nextWire=previousShapeChanged and x!=y)
        previousShapeChanged = diffs['shape']
        previousStrokeChanged = diffs['stroke']
        stats.update({k:int(v) for k,v in diffs.items()})
        if before or after or any(diffs.values()) or 'second' in h:
            details.append(dict(event=i,part=j,at=t,figure=slot.text,allowed=slot.pcs,
                                section=sec and sec['label'],visit=sec and sec['previous'],masked=masked,
                                originalShape=g['shape'],shape=h['shape'],receipt=h.get('second'),held=held,
                                originalLower=low,lower=newlow,firstDelta=shift,
                                oldHand=old[t]['after'],newHand=new[t]['after'],
                                before=before,after=after,changes=[k for k,v in diffs.items() if v]))
    stats['sameDoubleCount'] = int(stats['doublesBefore']==stats['doublesAfter'])
    stats['sameEndGrip'] = int(one['hand']['shape']==two['hand']['shape'])
    panel['counts'].update(stats)
    return dict(mode=one['mode'], name=one['name'], group=one['group'], seed=spec['seed'],
                amount=spec['florid'],original=prev['sha256'],trial=now['sha256'],
                selected=two['selected'],renderHashes=two['renderHashes'],
                counts=stats,details=details)


def main(baseline):
    api, meta = mount(baseline)
    tag = ('baseline' if baseline else 'trial')+'-'+meta['session'][:12]+'-'+meta['auditSHA256'][:10]
    dest = OUT/tag
    dest.mkdir(parents=True,exist_ok=True)
    panels = {k:dict(counts=Counter(),**{w:defaultdict(Counter) for w in
                 ('before','after','beforeRepeat','afterRepeat')}) for k in EXPECTED}
    print(dest,flush=True)
    index=[]
    with gzip.open(CACHE/'trial.jsonl.gz','rt') as stream, gzip.open(dest/'cases.jsonl.gz','wt') as log:
        for item in map(json.loads,stream):
            spec=item['spec']
            assert not 841000<=spec['seed']<842000
            try:
                take = replay(api,item,baseline)
                row = compare(item,take,panels[item['mode']])
            except Exception as error:
                error.add_note(str((item['mode'],item['name'],spec['seed'],spec['florid'])))
                raise
            log.write(json.dumps(row,allow_nan=False)+'\n')
            index.append({k:v for k,v in row.items() if k!='details'})
    assert {k:x['counts']['readings'] for k,x in panels.items()} == EXPECTED
    for name,p in panels.items():
        for section in ('before','after','beforeRepeat','afterRepeat'):
            for stat in p[section].values():
                stat['covered']=1-stat['missing']/stat['seconds']
        stats=p['counts']
        print(name,stats['readings'],'unchanged',stats['unchangedHash'],'shape',stats['shape'],
              'timing',stats['lowerTiming'],'directions',stats['lowerDirection'],
              'zero overlap',p['before']['all']['noSupport'],p['after']['all']['noSupport'])
    (dest/'report.json').write_text(json.dumps(dict(**meta,panels=panels,cases=index),indent=1)+'\n')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline',action='store_true')
    main(parser.parse_args().baseline)
