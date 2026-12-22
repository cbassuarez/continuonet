"""Render complete, MIDI-checked studies with the existing harpsichord and room."""
from pathlib import Path
from hashlib import sha256
import argparse
import json
import shutil
import numpy as np

from perform_study import ROOT, HERE, prepare, audit

BANK = ROOT/'local/pretrain/round-009/audio-player/instrument'
TAKES = ('gcf-major','gcf-minor','suspension','tonus','312','largo','grave','adagio-rise',
         'lumine','saeculi','spiritu','ave-interior','flow','ergo','spem','phinot-35','phinot-115')


def save(path, samples):
    from instrument import render as r
    args, raw = r.audio(samples)
    fmt = ['-map_metadata','-1','-fflags','+bitexact','-flags:a','+bitexact']
    r.ff('-v','error','-n',*args,*fmt,'-c:a','pcm_s24le',str(path.with_suffix('.wav')),data=raw)
    r.ff('-v','error','-n',*args,*fmt,'-b:a','256k',str(path.with_suffix('.mp3')),data=raw)
    for ext in ('.wav', '.mp3'):
        audio = r.ff('-v','error','-i',str(path.with_suffix(ext)),'-ac','2','-ar',str(r.SR),
                     '-f','f32le','-')[0]
        decoded = np.frombuffer(audio, '<f4').reshape(-1,2)
        # Some decoders leave a short tail of MP3 padding. Only silence may extend.
        padding = len(decoded) - len(samples)
        assert np.isfinite(decoded).all()
        assert padding == 0 or (ext == '.mp3' and 0 < padding <= 1152
                                and np.max(np.abs(decoded[-padding:])) < .0001)
        loudness, peak = r.meter(decoded)
        assert -35 < loudness < -15 and peak < -1
    return dict(seconds=round(len(samples)/r.SR,3), lufs_dbtp=r.meter(samples),
                sha256=sha256(path.with_suffix('.wav').read_bytes()).hexdigest())


def render(p):
    import record, sound
    from instrument import render as r
    assert p['instrument']=='harpsichord' and p['registration']['rank']=='8'
    _, sec = record.clock(p)
    size = r.frames(sec(p['length'])+1.8)
    x = np.zeros((size,2),dtype=np.float32)
    for n in p['actions']:
        a,b = (r.frames(.13+sec(n[k])) for k in ('on','end'))
        y = r.voice('harpsichord',n['m'],b-a)
        x[a:a+len(y)] += y[:size-a]
        z = .36*r.sample('release',n['m'])
        x[b:b+len(z)] += z[:size-b]
    x = sound.room(x)
    x[-r.frames(.22):] *= np.linspace(1,0,r.frames(.22))[:,None]
    return x


def release_measure(p):
    """Residual of the preceding pluck with room vs holding that note 80 ms too long."""
    import record, sound
    from instrument import render as r
    _, sec = record.clock(p)
    info = p['bass_turn']
    row = next(x for x in info['decisions'] if x['event']==info['selected'])
    measures = []
    for (start, end, m), (new, _, _) in zip(row['notes'], row['notes'][1:]):
        a, b, c = [sec(q/960) for q in (start, end, new)]
        onset = r.frames(c-a)
        def rms(stop):
            x = np.zeros((r.frames(2.),2),dtype=np.float32)
            y = r.voice('harpsichord', m, r.frames(stop-a))
            x[:len(y)] += y
            smp = sound.room(x)[onset:onset+r.frames(.06)]
            return float(np.sqrt(np.mean(smp**2)))
        measures.append(dict(gap_ms=round((c-b)*1000,3),
                             old_pluck_db_vs_overlap=round(20*np.log10(rms(b)/rms(c+.08)),2)))
    return measures


def run(src, dst, bank):
    import assess10
    from instrument import render as r
    assert (bank/'samples.json').read_bytes() == (r.HERE/'samples.json').read_bytes()
    r.HERE = bank
    dst.mkdir(parents=True, exist_ok=False)
    checks = {}
    def get(name, arm):
        base = src/name/arm
        p = json.loads(base.with_suffix('.json').read_text())
        raw = base.with_suffix('.mid').read_bytes()
        assert raw == assess10.encode(p) and p['specials']['midi']==sha256(raw).hexdigest()
        audit(p)
        return p
    def arms(group, folder):
        pieces = [get(name, arm) for name,arm,_ in group]
        xs = [render(p) for p in pieces]
        levels = [r.meter(x) for x in xs]
        gain = 10**(min(-19.8-max(v[0] for v in levels),-2.4-max(v[1] for v in levels))/20)
        for (name,arm,label),x in zip(group,xs):
            checks[label] = save(folder/label,x*gain)
            shutil.copyfile(src/name/(arm+'.mid'),folder/(label+'.mid'))
            print(label, checks[label]['seconds'], flush=True)
        return pieces, xs
    arms([(n,'steps',n) for n in TAKES[:2]],dst)
    for name in TAKES[2:]:
        arms([(name,'steps',name)],dst)
    private = dst.with_name(dst.name+'-engineering')
    private.mkdir()
    cases = json.loads((src/'summary.json').read_text())['keyboard']['changed']
    name = cases[0]
    pieces, waves = arms([(name,'base','one'), (name,'keyboard','two')], private)
    assert pieces[0]['trajectory'] == pieces[1]['trajectory']
    assert not np.array_equal(*waves)
    # Ignore FFT roundoff from convolving two complete takes.
    diff = np.max(np.abs(waves[0]-waves[1]),axis=1)
    checks['pair'] = dict(case=name, residual=release_measure(pieces[1]),
                          first_difference_seconds_above_1e_5=round(float(np.argmax(diff>1e-5))/r.SR,5))
    assert diff.max() > .001
    (private/'render.json').write_text(json.dumps(checks,indent=2)+'\n')


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--source', required=True, type=Path)
    cli.add_argument('--out', required=True, type=Path)
    cli.add_argument('--bank', default=BANK, type=Path)
    args = cli.parse_args()
    inputs = args.source.resolve(), args.out.resolve(), args.bank.resolve()
    prepare()
    run(*inputs)
