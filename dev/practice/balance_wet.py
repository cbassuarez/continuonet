"""Measure the five-bar pedal and two transfers on the recorded harpsichord.

Run .venv/bin/python -IB dev/practice/balance_wet.py PORT after the browser
audit. This uses the recorded keyboard, independent of training. Shared gain
comes from the mixed stereo signal. A solo render applies a different gain.
Mixed bands are estimates from the full recording and may overlap partials.
For the two transfers, run the browser with --panel on both ports, then
append --pairs to the Python command with the trial port.
Use --delayed with both browser commands and with --pairs for the late
third key in the repeated-C exercise and Rich D.
Use --returns instead of --delayed for the two sealed transfer examples.
Use --spelling instead for the C minor correction and the 15 dB check.
"""
import hashlib
import json
from pathlib import Path
import sys
import wave

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import figure_mix as mix
from figure_mix import np

FOLDER = HERE.parents[1]/'local/instrument_practice/balance/listen'
BASE = 63814
PIN = '6a1dc5aeab3fdc176fbac9673685d80bea6fc95af83bf59bf767c367cf2e7a91'
KEYS = {'D': [50, 62], 'F': [65], 'A': [57]}
WIDTH, FLOOR, MARGIN = .1, -55, 12


def wave_data(path, voice):
    assert hashlib.sha256(path.read_bytes()).hexdigest() == voice['sha256']
    with wave.open(str(path)) as w:
        assert (w.getframerate(), w.getsampwidth(), w.getnchannels()) == (mix.SR, 2, 2)
        raw = w.readframes(w.getnframes())
    assert hashlib.sha256(raw).hexdigest() == voice['pcmSHA256']
    return np.frombuffer(raw, '<i2').reshape(-1, 2) / 32768


def frame_levels(pcm, starts):
    # Mean square across both ears, so a common tone has the same RMS
    # in mono and stereo. Retain physical phase between the two Ds.
    n = round(WIDTH * mix.SR)
    power = np.r_[0., np.cumsum((pcm*pcm).mean(axis=1))]
    return 10*np.log10(np.maximum(1e-20, (power[starts+n]-power[starts])/n))


def masks(db, roles=KEYS):
    result = {}
    for k, role in enumerate(roles):
        other = np.min(np.delete(db, k, axis=0), axis=0)
        result[role] = (other > FLOOR) & (db[k] < other - MARGIN)
    return result


def summarize(times, db, r, reference):
    report = {}
    for k, (role, weak) in enumerate(masks(db).items()):
        count = lambda v: round(int(v.sum())*mix.HOP, 4)
        spans = mix.spans(weak, times, r)
        spans.update(belowFloor=count(db[k] < FLOOR),
                     weakAndBelowFloor=count(weak & (db[k] < FLOOR)),
                     weakOverlap=count(weak & reference[role]),
                     weakByBar=[count(weak & (times >= start) & (times < end))
                                for start, end in zip(r['bass'][:5], r['bass'][1:6])])
        report[role] = spans
    return report


def analyze(port, level, bands):
    root = FOLDER/str(port)
    name = f'pedal-{level}'
    r = json.loads((root/(name+'.json')).read_bytes())
    assert r['port'] == port and r['roles'] == KEYS and r['cut'] == r['bass'][5]
    assert r['config']['florid'] == level/100 and r['config']['seed'] == r['fresh']['bridge']['seed'] == 71111
    assert len(r['fresh']['notes']) == len(r['replay']['notes'])
    assert r['fresh']['recordings'] == r['replay']['recordings']
    assert len(r['notes']) == sum(r['voices'][role]['contacts'] for role in KEYS)
    probe = r['probe']
    assert max(probe[k] for k in ('preDb', 'gainProjectionDb', 'sharedDb')) < -100
    assert probe['columns'] == ['frame', *KEYS]
    starts = np.arange(0, r['cut']-WIDTH, mix.HOP)
    ix = np.rint(starts*mix.SR).astype(int)
    times = starts+WIDTH/2
    rows = np.array(probe['rows']).T
    assert np.array_equal(rows[0], ix)
    shared = rows[1:]
    reference = masks(shared)
    audio = {key: wave_data(root/v['file'], v) for key, v in r['voices'].items()}
    solo = np.stack([frame_levels(audio[key], ix) for key in KEYS])
    compare = {'shared':shared, 'solo':solo}
    for n, tones in bands.items():
        assert {k for k, _ in tones} == {2, 5, 9}
        t, db = mix.measure(audio['mix'], r['cut'], tones, WIDTH)
        assert np.array_equal(times, t)
        compare['band'+str(n)] = db

    old = (FOLDER.parent.parent/'handoff/listen/8855') if port == BASE else (FOLDER/str(BASE))
    prior = json.loads((old/(name+'.json')).read_bytes())
    if port == BASE:
        assert r['session'] == PIN
        assert prior['bridge']['sha256'] == r['fresh']['bridge']['sha256']
        source = wave_data(old/(name+'.wav'), prior['voice'])
    else:
        assert prior['session'] == PIN
        voice = prior['voices']['mix']
        source = wave_data(old/voice['file'], voice)
    assert r['config'] == prior['config']
    n = min(len(audio['mix']), len(source))
    delta = audio['mix'][:n] - source[:n]
    peak = int(round(np.max(np.abs(delta))*32768))
    power = np.mean(delta**2)
    rms = float(10*np.log10(power)) if power else None
    if port == BASE or level == 0:
        assert len(audio['mix']) == len(source) and peak <= 4 and (rms is None or rms < -115)
    values = {method:summarize(times, db, r, reference) for method, db in compare.items()}
    return dict(level=level, hash=r['fresh']['bridge']['sha256'], session=r['session'], cut=r['cut'],
                contacts=len(r['notes']), allContacts=len(r['fresh']['notes']),
                play=r['fresh']['url'], saved=r['fresh']['link'], starts=len(times),
                preAndPost={k:v for k,v in probe.items() if k != 'rows'}, levels=values,
                previous=dict(port=8855 if port==BASE else BASE, rmsDb=rms, peakLsb=peak),
                audio=r['voices'], metadata=name+'.json')


def save(path, text):
    if path.exists():
        assert path.read_text() == text, 'refusing to overwrite '+str(path)
    else:
        with path.open('x') as handle:
            handle.write(text)


def room_roles(r):
    """Report alternating full-mix shared gain and solo compression separately."""
    p = r['probe']
    roles = list(r['roles'])[:3]
    assert p['columns'] == ['frame', *r['roles']]
    assert max(p[k] for k in ('preDb','gainProjectionDb','sharedDb')) < -100
    frames = np.array(p['rows']).T
    starts = frames[0].astype(int)
    times = r.get('begin',0) + np.arange(len(starts))*mix.HOP + WIDTH/2
    assert times[-1]+WIDTH/2 <= r['cut'] and np.all(np.abs((times-WIDTH/2)*mix.SR-starts)<.501)
    assert sum(v['contacts'] for k,v in r['voices'].items() if k != 'mix') == r['voices']['mix']['contacts']
    folder = FOLDER / str(r['port'])
    solo = np.stack([frame_levels(wave_data(folder/r['voices'][k]['file'], r['voices'][k]), starts)
                     for k in roles])
    result = dict(sharedDb=p['sharedDb'], soloDb=p['soloDb'])
    for name, values in [('shared', frames[1:4]), ('solo', solo)]:
        weak = masks(values, roles)
        result[name] = {key:mix.spans(flag,times,r) for key,flag in weak.items()}
    return result


def pair_wave(a, b, offset):
    """Original gain. Use equal 6 s excerpts, then reinsert the WAV header."""
    import io
    sr, frames, edge = mix.SR, 6*mix.SR, round(offset*mix.SR)
    pause = round(.6*sr)
    gain = np.ones(frames)
    if offset:
        rise = round(.025*sr)
        gain[:rise] = np.linspace(0,1,rise)
    fall = round(.12*sr)
    gain[-fall:] = np.linspace(1,0,fall)
    def clip(pcm):
        return np.rint(pcm[edge:edge+frames]*gain[:,None]*32768).astype('<i2').tobytes()
    raw = io.BytesIO()
    with wave.open(raw, 'wb') as writer:
        writer.setparams((2,2,sr,0,'NONE','not compressed'))
        writer.writeframes(clip(a)+bytes(pause*4)+clip(b))
    return raw.getvalue()


def late_attack(name, trial, field, added):
    """Measure the split key release, the other two starts and the retake."""
    release, onset = added[0][2],added[1][1]
    preceding = [n for n in trial[field]['notes'] if onset-.1 < n[1] < onset]
    assert len(preceding)==2 and preceding[0][1]==preceding[1][1]
    expected = {'pedal-75':[62,65], '73705-repeated':[79,84],
                '73741-repeated-25':[52,57], '73746-repeated-75':[74,78],
                '73769-non-tonic-25':[70,75], '73743-repeated-75':[55,59]}[name]
    assert sorted(n[0] for n in preceding)==expected
    gap = (onset-release)*1000
    delay = (onset-preceding[0][1])*1000
    assert 45<=gap<=60 and 49<=delay<=60
    return dict(keys=expected, at=preceding[0][1], resetMs=gap, delayMs=delay)


def transfer(a, b, lines, spelling=False):
    """Keep stereo room windows separate from dry key-down estimates."""
    sealed = [r['item']['seal'] for r in (a,b)]
    assert sealed[0]['inputsSHA256']==sealed[1]['inputsSHA256']
    assert sealed[1]['session']==b['session']
    name = a['item']['label']
    study = 'spelling' if name=='73769-non-tonic-25' else 'returns'
    path = FOLDER.parent/study/'compare'/(b['session'][:12]+'.json')
    dry = next(row for row in json.loads(path.read_bytes())['rows'] if row['name']==name)
    for arm,r in zip(('before','after'), (a,b)):
        assert r['item']['native']['wireSHA256']==dry[arm]
        assert r['begin']==dry['begin'] and r['cut']==dry['end']
    roles = ['root','third','fifth']
    x,y = [np.array(r['probe']['rows']).T for r in (a,b)]
    assert np.array_equal(x[0],y[0])
    times = a['begin']+np.arange(len(x[0]))*mix.HOP+WIDTH/2
    data = dict(seals=sealed, stereoWidth=WIDTH, hop=mix.HOP, comparatorFloor=FLOOR, margins={})
    if spelling:
        data['sourcePanel']=study
        data['clarity']={}
    for margin in (9,12,15):
        observed = {}
        for i,role in enumerate(roles):
            reference = lambda v:np.min(np.delete(v[1:4],i,axis=0),axis=0)
            old,new = reference(x),reference(y)
            gate = (old>FLOOR) & (new>FLOOR)
            mask = (old>FLOOR) & (x[1+i]<old-margin)
            candidate = (new>FLOOR) & (y[1+i]<new-margin)
            spans = lambda v:mix.spans(v,times,a)
            observed[role] = dict(before=spans(mask)['seconds'],after=spans(candidate)['seconds'],
                                  jointBefore=spans(mask & gate)['seconds'],
                                  jointAfter=spans(candidate & gate)['seconds'],
                                  gains=spans(mask & ~candidate), losses=spans(candidate & ~mask),
                                  dry=dry['timings'][str(margin)][role+'Weak'])
        data['margins'][margin]=observed
        if spelling:
            def clear(db):
                peak = db[1:4].max(axis=0)
                return (peak>FLOOR) & (db[1:4].min(axis=0)>=peak-margin)
            old,new = clear(x),clear(y)
            data['clarity'][margin]=dict(before=spans(old)['seconds'],after=spans(new)['seconds'],
                gains=spans(new & ~old),losses=spans(old & ~new),
                net=round(float((new.sum()-old.sum())*mix.HOP),6),
                dry=dry['timings'][str(margin)]['clear'])
    main=data['margins'][12]
    lines.extend(['Weak time in the recorded room uses the full mix’s compressor gain. '
                  'A key counts as weak when it is more than 12 dB below both other chord members '
                  'and both exceed −55 dBFS. Windows are 100 ms, spaced 25 ms apart.', '',
                  '| Role | Earlier | New |', '| --- | --- | --- |'])
    for role,entry in main.items():
        lines.append(f"| {role.title()} | {entry['before']:.3f} s | {entry['after']:.3f} s |")
    lines.append('')
    if spelling:
        lines.extend(['Clarity counts time when the strongest of the three roles exceeds '
                      '−55 dBFS and all three fit within the indicated range. The dry estimate '
                      'counts held keys. The stereo measurement includes release and room decay.', '',
                      '| Range | Earlier room | New room | Earlier dry | New dry |',
                      '| --- | --- | --- | --- | --- |'])
        for margin,c in data['clarity'].items():
            lines.append(f"| {margin} dB | {c['before']:.3f} s | {c['after']:.3f} s | "
                         f"{c['dry']['before']:.3f} s | {c['dry']['after']:.3f} s |")
        lines.append('')
        if name=='73743-repeated-75':
            (lo,hi),=data['clarity'][15]['dry']['lossAt']
            frames=[]
            for k in np.flatnonzero((times>=lo-1e-6)&(times<=hi+1e-6)):
                z=dict(center=float(times[k]))
                for arm,values in zip(('before','after'),(x,y)):
                    db=values[1:4,k]
                    z[arm]=dict(zip(roles,db),spread=float(np.ptp(db)),
                                clear15=bool(db.max()>FLOOR and np.ptp(db)<=15))
                frames.append(z)
            assert len(frames)==3
            data['wetNearDryLoss']=frames
            lines.extend([f"The dry estimate loses clarity at {lo:.3f}–{hi:.3f} s. "
                          "These room windows center on the same interval.", '',
                          '| Center | Earlier range | New range |', '| --- | --- | --- |'])
            for z in frames:
                lines.append(f"| {z['center']:.3f} s | {z['before']['spread']:.2f} dB | "
                             f"{z['after']['spread']:.2f} dB |")
            lines.append('')
        if name=='73769-non-tonic-25':
            marks=[]
            for r in (a,b):
                assert 'G2:n3*3' in r['config']['text']
                for arm in ('fresh','replay'):
                    dominant=r[arm]['bass'][5:7]
                    notes=[n for n in r[arm]['notes'] if dominant[0]<=n[1]<dominant[1]]
                    assert {n[0] for n in notes}=={43,71,62,67}
                    glyphs = r[arm]['spellingProof']
                    assert {g['pen'] for g in glyphs}=={'natural','3'} and all(g['visible'] for g in glyphs)
                    pos = {g['pen']:g['x'] for g in glyphs}
                    assert pos['natural']<pos['3']
                    marks.append(dict(port=r['port'],arm=arm,glyphs=glyphs,notes=notes))
            data['spelling']=marks
            lines.extend(['The sixth bass entry shows ♮3 in both Play and saved replay. '
                          f'The G2 at {a["fresh"]["bass"][5]:.3f} s sounds with B4, D4 and G4. '
                          'The short pair covers the earlier E-flat harmony. The complete '
                          'recordings below include the G2 cadence.', ''])
    if name=='73746-repeated-75':
        # The dry estimate uses the center of each 25 ms bin. The closest
        # two room windows straddle the dry center by 12.5 ms on either side.
        (lo,hi), = main['third']['dry']['lossAt']
        affected=np.flatnonzero((times>=lo-1e-6)&(times<=hi+1e-6))
        assert len(affected)==2
        cells = []
        for k in affected:
            z=dict(center=float(times[k]))
            for arm,values in zip(('before','after'),(x,y)):
                root,third,fifth=values[1:4,k]
                z[arm]=dict(root=root,third=third,fifth=fifth,
                            belowBothDb=min(root,fifth)-third,
                            weakThird=bool(min(root,fifth)>FLOOR and min(root,fifth)-third>MARGIN))
            cells.append(z)
        data['wetNearDryLoss']=cells
        lines.extend([f"The dry estimate adds one weak-third bin at {lo:.3f}–{hi:.3f} s. "
                      "The two nearest room windows bracket its midpoint.", '',
                      '| Center | Earlier F♯5 | New F♯5 | Earlier A4 | New A4 |',
                      '| --- | --- | --- | --- | --- |'])
        for z in cells:
            lines.append(f"| {z['center']:.3f} s | {z['before']['third']:.2f} dBFS | "
                         f"{z['after']['third']:.2f} dBFS | {z['before']['fifth']:.2f} dBFS | "
                         f"{z['after']['fifth']:.2f} dBFS |")
        lines.append('')
    return data


def compare(port, delayed=False, returns=False, spelling=False):
    import collections
    assert port!=BASE and sum([delayed,returns,spelling])<=1
    root = FOLDER/str(port)
    # Start, pitch, spelling, description. Zero at the first attack in G minor.
    focus = {'pedal-25': (10,65,'F4','fourth bar of the D pedal'),
             '73705-non-tonic': (6.5,81,'A5','third above the subdominant in C major'),
             '73708-isolated': (0,74,'D5','fifth above a single nine-quarter G minor bass')}
    if delayed:
        focus = {'73705-repeated': (4.25,76,'E5','repeated C-major harmony'),
                 'pedal-75': (2.5,57,'A3','second bar of the D pedal')}
    if returns:
        focus = {'73741-repeated-25': (7.75,61,'C♯4','repeated A-major harmony'),
                 '73746-repeated-75': (5.1,69,'A4','repeated D-major harmony')}
    if spelling:
        focus = {'73769-non-tonic-25': (6.5,79,'G5','E-flat harmony in C minor'),
                 '73743-repeated-75': (12.2,62,'D4','repeated G-major harmony')}
    lines = ['# Harpsichord balance', '',
             'Each pair starts with six seconds from the earlier reading. The new reading begins '
             'at 6.600 s. Both use the original gain, with 600 ms of silence between them. '
             'Fades affect only the excerpt edges. Each pair comes from the full room recording, '
             'including the sound of the preceding harmony.', '']
    rows = []
    for name in list(focus)+([] if delayed or returns or spelling else ['pedal-0','pedal-50','pedal-75','pedal-100']):
        a,b = [json.loads((FOLDER/str(p)/(name+'.json')).read_bytes()) for p in (BASE,port)]
        assert a['session']==PIN and a['config']==b['config']
        assert a['bass']==b['bass'] and a['fresh']['length']==b['fresh']['length']
        assert a['roles']==b['roles'] and a['fresh']['recordings']==b['fresh']['recordings']
        for key in ('strings.js','audio.js','samples/room.flac','instrument.json','script.js'):
            assert a['manifest'][key]==b['manifest'][key]
        pair = []
        for r in (a,b):
            fresh = r['fresh']
            native = r['item'].get('native')
            if native:
                assert fresh['bridge']['sha256']==fresh['singleTry']['sha256']==native['sha256']
                assert fresh['singleTry']['notes']==fresh['bridge']['notes']
            assert len(r['replay']['notes'])==len(fresh['notes'])
            pair.append(dict(session=r['session'], hash=fresh['bridge']['sha256'],
                             play=fresh['url'],saved=fresh['link'],contacts=len(fresh['notes']),
                             notes=r['voices']['mix']['contacts'],voice=r['voices']['mix'],
                             levels=room_roles(r)))
        x,y = [wave_data(FOLDER/str(r['port'])/r['voices']['mix']['file'],r['voices']['mix']) for r in (a,b)]
        assert x.shape==y.shape
        def differences(field, first, second):
            def bag(r):
                return collections.Counter(map(tuple,r[field]['notes']))
            return list((bag(first)-bag(second)).elements())
        removed,added = differences('fresh',a,b),differences('fresh',b,a)
        lost,new = differences('replay',a,b),differences('replay',b,a)
        delta = np.abs(x-y)
        rms = lambda z: float(10*np.log10(np.mean(z*z))) if z.any() else None
        peak = int(np.max(delta)*32768)
        row = dict(name=name,arms=pair,removed=removed,added=added,removedReplay=lost,
                   addedReplay=new,peakLsb=peak,rmsDb=rms(delta))
        lines.extend(['## '+name,''])
        if name in focus:
            start,m,note,detail = focus[name]
            assert len(removed)==len(lost)==1 and len(added)==len(new)==2
            for old,retakes in ((removed,added),(lost,new)):
                assert {n[0] for n in old+retakes}=={m}
                assert retakes[0][1]==old[0][1] and retakes[1][2]==old[0][2]
                assert retakes[0][2]<retakes[1][1]
            release, onset = added[0][2],added[1][1]
            sr=mix.SR
            lead = delta[:int(release*sr)]
            assert np.max(lead)*32768 < 8 and (rms(lead) is None or rms(lead)<-110)
            ix = np.flatnonzero(np.any(delta>8/32768,axis=1))
            first = float(ix[0]/sr)
            assert release <= first < onset+.02 and start<release<onset<start+6
            focus_audio = delta[round(sr*start):round(sr*(start+6))]
            clip = pair_wave(x,y,start)
            file = name+'-pair.wav'
            path = root/file
            if path.exists():
                assert path.read_bytes()==clip
            else:
                with path.open('xb') as handle:
                    handle.write(clip)
            at = onset-start+6.6
            row['pair']=dict(file=file,sha256=hashlib.sha256(clip).hexdigest(),offset=start,
                             description=detail,note=note,duration=6,trialStart=6.6,onset=onset,
                             release=release,firstAbove8LSB=first,preDb=rms(lead),newOnset=at,
                             originalPoint=onset-start,clipResidualDb=rms(focus_audio))
            lines.extend([f'[{note} in the {detail}]({file})','',
                          f'Compare the held key at {onset-start:.3f} s with its new attack at '
                          f'{at:.3f} s. The full reading places the new attack at {onset:.3f} s.', ''])
            if delayed or returns or spelling:
                live=late_attack(name,b,'fresh',added)
                replay=late_attack(name,b,'replay',new)
                row['timing']=dict(fresh=live,replay=replay)
                preceding={57:'D4 and F4',76:'G5 and C6',61:'E3 and A3',69:'D5 and F♯5',
                           79:'B♭4 and E♭5',62:'G3 and B3'}[m]
                lines.extend([f"{note} returns {live['delayMs']:.1f} ms after {preceding}, "
                              f"{live['resetMs']:.1f} ms after its release. The saved take "
                              f"gives {replay['delayMs']:.0f} ms and {replay['resetMs']:.0f} ms "
                              "on its 5 ms grid.", ''])
            if returns or spelling:
                row['transfer']=transfer(a,b,lines,spelling)
        else:
            assert not (removed or added or lost or new)
            assert pair[0]['hash']==pair[1]['hash'] and peak<=4 and (row['rmsDb'] is None or row['rmsDb']<-115)
            lines.extend(['Both readings use the same contacts.', ''])
        for source,arm in zip(('Control','Trial'),pair):
            folder = '../'+str(BASE)+'/' if source=='Control' else ''
            lines.append(f"- {source} [Play](<{arm['play']}>) · [Saved take](<{arm['saved']}>) · "
                         f"[Full room render]({folder}{arm['voice']['file']})")
        lines.append('')
        rows.append(row)
        print(name, row.get('pair',{}).get('newOnset'), row['rmsDb'],
              [[v['seconds'] for v in arm['levels']['shared'].values()] for arm in pair])
    save(root/('spelling.json' if spelling else 'returns.json' if returns else 'comparison.json'),
         json.dumps(dict(control=BASE,trial=port,results=rows),indent=2,allow_nan=False)+'\n')
    save(root/('spelling.md' if spelling else 'returns.md' if returns else 'pairs.md'),'\n'.join(lines)+'\n')


if __name__ == '__main__':
    port = int(sys.argv[1])
    if '--pairs' in sys.argv:
        compare(port, '--delayed' in sys.argv, '--returns' in sys.argv, '--spelling' in sys.argv)
        sys.exit(0)
    bands = {n:mix.pitches(mix.targets(), n) for n in (1,4)}
    results = []
    links = ['# Five bars on D', '',
             'The mixed recording plays all four keys at the original gain. Each separate WAV '
             'uses the same room with its own compression. The shared measurements use the '
             'compressor gain from the complete mix for every role.', '',
             'Weak time in seconds counts a role more than 12 dB below both others while both '
             'are above −55 dBFS. Windows are 100 ms, spaced 25 ms apart.', '',
             '| Setting | F4 | A3 | D3 and D4 | Listen | Player |',
             '| --- | --- | --- | --- | --- | --- |']
    for level in (0,25,50,75,100):
        row = analyze(port, level, bands)
        results.append(row)
        print(level, row['previous'])
        for method, roles in row['levels'].items():
            print(method, [roles[k]['seconds'] for k in 'FAD'])
        values = ' | '.join(f"{row['levels']['shared'][k]['seconds']:.3f}" for k in 'FAD')
        clips = ' · '.join(f"[{k}]({v['file']})" for k,v in row['audio'].items())
        links.append(f"| {level}% | {values} | {clips} | [Play](<{row['play']}>) · [Saved](<{row['saved']}>) |")
    assert len(set(r['session'] for r in results)) == 1
    data = dict(port=port, keys=KEYS, window=WIDTH, hop=mix.HOP, minComparatorsDbfs=FLOOR,
                belowEachDb=MARGIN, bands=bands, results=results)
    save(FOLDER/str(port)/'summary.json', json.dumps(data, indent=2, allow_nan=False)+'\n')
    save(FOLDER/str(port)/'urls.md', '\n'.join(links)+'\n')
