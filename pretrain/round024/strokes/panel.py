"""Bounded paired performance panel inside a pristine R024 archive."""
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
from subprocess import check_output
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT/'local/round024/strokes'
ARCHIVE = ROOT/'local/round024/player-1aad0e02855e.zip'
DIGEST = 'b5a6b6a71ad13151fe5ad508c696115d07734586afaaee8a11396ccd967117c7'
STUDIES = {
    'carry': ('C',78,'C3*4 | A2*4 | F3*4 | D3*4 | G3*4 | E3*4 | F3*4 | G3*4 | C3*4'),
    'step': ('C',82,'C3*4 | D3*4 | E3*4 | F3*4 | G3*4 | A3*4 | G3*4 | C3*4'),
    'minor': ('Dm',76,'D3*4 | G3*4 | F3*4 | E3:6*4 | D3*4 | Bb2*4 | A2:5#3*4 | D3*4'),
    'high': ('G',88,'G3*4 | A3*4 | B3:6*4 | C4*4 | D3*4 | E3*4 | D3*4 | G3*4'),
    'figure': ('G',94,'G2*2 B2:6*2 | C3*2 A2*2 | D3:54-53*4 | G2*4'),
    'quick': ('C',148,'C3 D3 E3 F3 | G3 A3 G3*2 | C3*4')
}
SEEDS = range(24931,24939)


def config(name, seed, instrument='harpsichord'):
    key,bpm,text = STUDIES[name]
    return dict(text=text, key=key, meter=4, seed=seed, bpm=bpm, timing='auto', instrument=instrument,
                school='continuo', closing='key', study=dict(mode='reference'))


def isolated(study):
    OUT.mkdir(parents=True,exist_ok=True)
    assert sha256(ARCHIVE.read_bytes()).hexdigest()==DIGEST
    env = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', VECLIB_MAXIMUM_THREADS='1')
    with TemporaryDirectory(dir=OUT) as tmp:
        folder = Path(tmp)
        with ZipFile(ARCHIVE) as z:
            z.extractall(folder)
        manifest = folder/'r024/manifest.json'
        meta = json.loads(manifest.read_bytes())
        files = {p.relative_to(folder).as_posix():sha256(p.read_bytes()).hexdigest()
                 for p in folder.rglob('*') if p.is_file() and p!=manifest}
        assert meta['files']==files
        assert meta['sha256']==sha256(json.dumps(files,sort_keys=True).encode()).hexdigest()
        return json.loads(check_output([sys.executable,'-IB',str(HERE/(study+'.py')),'--inside'],
                                       text=True,cwd=folder,env=env))


def assess():
    import reader, strokes24 as st, keyaudit
    from r024 import ledger24
    rows, examples = [], {}
    for name in STUDIES:
        for seed in SEEDS:
            for instrument in ('organ','harpsichord'):
                uid = [name,seed,instrument]
                row = dict(id=uid,offers={})
                rows.append(row)
                cfg = config(*uid)
                try:
                    p = reader.chains(**cfg)
                except reader.NoReading as exc:
                    row['declined'] = str(exc.args[0])
                    continue
                baseline = ledger24.fingerprint(p)
                ref = reader.verified24(p)
                base = reader.performance(p)
                notes,tempo,ppq = keyaudit.decode(ref)
                row['source'] = base['midi']
                for mode in st.MODES:
                    q = st.apply(p,mode)
                    log = q['strokes24']
                    r = row['offers'][mode] = dict(status=log['status'],sha256=log['sha256'],
                                                  declines=log['declines'])
                    assert ledger24.fingerprint(p)==baseline
                    assert log['reference']==row['source']
                    data = reader.verified24(q)
                    if not log['applied']:
                        assert ref==data and reader.performance(q)==base
                        assert q['fingering']==p['fingering']
                        continue
                    change = log['change']
                    cut = change['cut']
                    slot = change['slot']
                    actual = change['observed']
                    heard,tm,res = keyaudit.decode(data)
                    assert ref!=data and (tm,res)==(tempo,ppq)
                    assert [n for n in heard if n[0]<cut or not n[3]]==[n for n in notes if n[0]<cut or not n[3]]
                    def prefix(take):
                        return [n for n in take['fingering']['assignments'] if n['tick']<cut]
                    assert prefix(q)==prefix(p)
                    record = reader.performance(q)
                    right = record['summary']['physical']['R']
                    r.update(event=change['event'],slot=slot,delta=len(heard)-len(notes),
                             span=actual['span_ms'],inner=actual.get('inner'),lifts=actual.get('lifts_ms'),
                             overlap=actual.get('overlap_ms'), left=actual.get('lh_semitones'),
                             shift_ms=max(map(abs,actual['first_attack_shifts_ms'])),
                             future=change['future_refingered'],margin_ms=right['min_margin_ms'])
                    # Retain the first example per mode. Prefer a genuine middle key for both holds.
                    if mode not in examples or actual.get('inner') and not examples[mode]['observed']['inner']:
                        examples[mode] = dict(source=uid,slot=slot,event=change['event'],reference=row['source'],
                                              sha256=log['sha256'],observed=actual,sonority=change.get('sonority'))
    return dict(rows=rows,examples=examples)


def summarize(data):
    rows = [row for row in data['rows'] if 'source' in row]
    stats = dict(archive=DIGEST,attempts=len(data['rows']),verified=len(rows),
                 unique=len(set(r['source'] for r in rows)),modes={})
    for mode in rows[0]['offers']:
        offers = [(r['id'],r['offers'][mode]) for r in rows]
        active = [(uid,a) for uid,a in offers if a['status']=='explicit']
        results = [a for _,a in active]
        def limits(values):
            xs = list(values)
            return [min(xs),max(xs)] if xs else None
        stats['modes'][mode] = dict(
            status=Counter(a['status'] for _,a in offers), unique=len(set(a['sha256'] for a in results)),
            applied_by_instrument=Counter(uid[-1] for uid,_ in active),
            applied_by_study=Counter(uid[0] for uid,_ in active),
            earlier_or_declined_slots=Counter(d['reason'] for _,a in offers for d in a['declines']),
            changed_future_fingers=sum(a['future']>0 for a in results),
            min_right_margin_ms=limits(a['margin_ms'] for a in results if a['margin_ms'] is not None),
            inner=sum(bool(a['inner']) for a in results),
            extra_keys=limits(a['delta'] for a in results),
            largest_first_shift_ms=limits(a['shift_ms'] for a in results),
            span_ms=limits(a['span'] for a in results),
            overlap_ms=limits(a['overlap'] for a in results if a['overlap'] is not None),
            lifts_ms=limits(g for a in results for g in a['lifts'] or []),
            left_reach=limits(a['left'] for a in results if a['left'] is not None))
    def paired(row):
        a,b = (row['offers'][m] for m in ('held_up','held_down'))
        return a.get('event') is not None and a.get('event')==b.get('event') and a['sha256']!=b['sha256']
    stats['both_directions_same_cut'] = sum(paired(row) for row in rows)
    stats['both_directions_inner'] = sum(paired(row) and row['offers']['held_up']['inner'] for row in rows)
    return stats


def main():
    data = isolated('panel')
    stats = summarize(data)
    path = OUT/'panel.json'
    path.write_text(json.dumps(data,indent=1,allow_nan=False)+'\n')
    stats.update(rows_sha256=sha256(path.read_bytes()).hexdigest(),examples=data['examples'])
    (HERE/'results.json').write_text(json.dumps(stats,indent=1,allow_nan=False)+'\n')
    print('Verified',stats['verified'],'of',stats['attempts'])
    for mode,r in stats['modes'].items():
        print(mode,dict(r['status']),dict(r['applied_by_instrument']),dict(r['applied_by_study']))
    print('Both directions',stats['both_directions_same_cut'],'inner',stats['both_directions_inner'])


if __name__=='__main__':
    if sys.argv[1:]==['--inside']:
        sys.path[:0] = [str(Path.cwd()),str(HERE)]
        print(json.dumps(assess(),allow_nan=False))
    else:
        main()
