"""Check matched room renders against actual native notes and the earlier band test."""
import json
from hashlib import sha256
from pathlib import Path
import sys
import wave
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import figure_mix as mix
from figure_mix import np

ROOT = mix.LOCAL.parent/'handoff'
SESSION = 'bd7d67e0fbf3'
PINS = {8850:'150e45ecdf36', 8855:SESSION}


def audio(prefix, packet, name):
    path = prefix.parent/(name+prefix.name+'.wav')
    assert sha256(path.read_bytes()).hexdigest() == packet['sha256']
    with wave.open(str(path)) as w:
        assert (w.getsampwidth(), w.getframerate(), w.getnchannels()) == (2, mix.SR, 2)
        return np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2)/32768.


def check(label, meta):
    kind, percent = label.split('-')
    bb = kind=='bb'
    keys = [46,58,62,65] if bb else [50,62,65,57]
    row = next(r for r in meta['bb' if bb else 'rows'] if r['level']==int(percent)/100
               and r['seed']==(73152 if bb else 71111))
    with patch.object(mix,'KEYS',keys):
        freq = mix.targets()
        # The original analyzer names its three channels 2,5,9. Map actual
        # pitch classes by harmonic role without transposing any frequency.
        labels = dict(zip([k%12 for k in keys], [2,2,5,9]))
        bands = {n:[(labels[k],f) for k,f in mix.pitches(freq,n)] for n in (1,4)}
    report = dict(keys=keys, frequency=freq, bands=bands, changed=bool(row['added']))
    for port, arm in zip(PINS, ('control','trial')):
        prefix = ROOT/'listen'/str(port)/label
        r = json.loads(prefix.with_suffix('.json').read_bytes())
        assert r['session'].startswith(PINS[port]) and r['config']['seed']==row['seed']
        assert r['bridge']['sha256'] == row[arm]['sha256' if bb else 'hash']
        assert set(n[0] for n in r['notes']) == set(keys)
        assert r['cut'] == r['bass'][5]
        sound = audio(prefix,r['voice'],'')
        full = audio(prefix,r['whole'],'whole-')
        if arm=='control':
            source, whole, beat, notes = sound, full, r['bass'], r['notes']
        else:
            assert beat == r['bass'] and source.shape == sound.shape and whole.shape == full.shape
            added = [n for n in r['notes'] if n not in notes]
            lost = [n for n in notes if n not in r['notes']]
            assert len(added)==len(lost)*2==2*len(row['added'])
            assert all(n[0]==keys[2] for n in added+lost)
            report.update(replaced=lost, returns=added)
            # The two WebAudio runs can round to adjacent int16 values
            # even with identical contact lists. Keep the peak and RMS of
            # the residual for every control as well as the first larger change.
            delta = np.abs(whole-full)
            report.update(peakLSB=int(32768*delta.max()), rmsDelta=float(np.sqrt((delta**2).mean())))
            changed = np.flatnonzero((delta > 1/32768).any(axis=1))
            assert bool(len(changed)) == bool(lost)
            if len(changed):
                first = int(changed[0])/mix.SR
                start = min(n[2] for n in added)
                assert first >= start-.10
                report.update(firstChange=first, lastChange=int(changed[-1])/mix.SR,
                              peakDelta=float(abs(full-whole).max()))
        windows = {}
        for width in (.1,.15):
            for partial, tones in bands.items():
                times, db = mix.measure(sound,r['cut'],tones,width)
                entry = {}
                if {k for k,_ in tones} == {2,5,9}:
                    entry = {str(floor):mix.summary(times,db,r,floor) for floor in (-58,-55,-52)}
                # In Bb the third partial of the bass masks every measured
                # partial of F4. A missing band cannot count as a quiet key.
                # Report the independent third band on both chords.
                if row['added']:
                    # Compare a fixed 400 ms window after the bar's opening roll.
                    bar = 2 if bb else 3
                    active = (times >= r['bass'][bar]+.15) & (times < r['bass'][bar]+.55)
                    assert active.any() and any(k == 5 for k,_ in tones)
                    entry['thirdBand'] = round(float(10*np.log10(np.mean(10**(db[1,active]/10)))),3)
                windows[f'{width}/{partial}'] = entry
        report[arm] = dict(port=port,url=r['url'],audio=r['voice']['sha256'],
                           midi=r['bridge']['sha256'], peak=r['whole']['peak'], windows=windows)
    return report


if __name__=='__main__':
    folder = ROOT/SESSION
    native = json.loads((folder/'native.json').read_bytes())
    rows = {}
    for name in ('pedal-0','pedal-25','pedal-50','pedal-75','pedal-100','bb-50','bb-100'):
        r = rows[name] = check(name,native)
        for width in (.1,.15):
            for n in (1,4):
                windows = [r[k]['windows'][f'{width}/{n}'] for k in ('control','trial')]
                if r['changed']:
                    print(name,width,n,'third band',[w['thirdBand'] for w in windows])
                if '-55' not in windows[0]:
                    continue
                pair = [w['-55'] for w in windows]
                if width==.1 or r['changed']:
                    print(name,width,n,[(a['thirdBelowBoth']['seconds'],
                          (a['thirdBelowBoth']['longest'] or {}).get('duration',0),
                          a['fifthOverD']['seconds'],a['simultaneous']['seconds']) for a in pair])
    (folder/'room.json').write_text(json.dumps(rows,indent=1)+'\n')
