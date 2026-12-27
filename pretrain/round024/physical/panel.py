"""Run a fixed R023 archive as one isolated worker and log all attempted outcomes."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import os
from subprocess import check_output
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / 'local/round024/physical'
ARCHIVE = ROOT / 'local/round023/player-50e43788b5e3.zip'
DIGEST = '716a9f3652bb97977a10d01b4540038c418a8b127e1dbacf40d9d0ac4cb247ac'
FRESH = range(24011, 24019)
MECHANICS = range(24021, 24025)
JOINS = {
    'C': ('C',80,'C3*4 F3*4 G3*4 C3*4 A2*4 D3*4 G2*4 C3*4',[3]),
    'D': ('Dm',80,'D3*4 Bb2*4 A2:5#3*4 D3*4 F3*4 G2*4 A2:5#3*4 D3*4',[6]),
    'G': ('G',88,'G2*4 C3*4 D3*4 G2*4 E3*4 A2*4 D3*4 G2*4',FRESH),
    'Bb': ('Bb',76,'Bb2*4 Eb3*4 F3*4 Bb2*4 G2*4 C3*4 F2*4 Bb2*4',FRESH),
}
LEAP = 'C2*2 A3*2 | D2*2 B3:6*2 | C2*2 G3*2 | C3*4'
STUDIES = {
    'preparation': ('C',76,'C3*3 B2:6 | A2*2 D3:6*2 | F2 G2:54-53*3 | C3*4',[23001]),
    'shared': ('G',84,'G2*2 B2:6*2 | C3*2 A2*2 | D3:54-53*4 | G2*4',MECHANICS),
    'inner': ('F',72,'F2*2 A2:6*2 | Bb2*2 D3:6*2 | C3:54-53*4 | F2*4',MECHANICS),
    'leap': ('C',96,LEAP,MECHANICS),
    'fast': ('C',144,LEAP,MECHANICS),
    'repeat': ('Dm',90,'D2*3 | F3*1.5 E3:6*1.5 | G2*3 | A2:54-5#3*3',MECHANICS),
}


def configs():
    for group, bank in [('clause',JOINS), ('mechanics',STUDIES)]:
        for name,(key,bpm,text,seeds) in bank.items():
            if group == 'clause':
                text = ' | '.join(text.split())
            for seed in seeds:
                for instrument in ('harpsichord','organ'):
                    cfg = dict(key=key,bpm=bpm,text=text,meter=4,seed=seed,timing='micro',
                               instrument=instrument,school='continuo',florid=1,closing='key')
                    if name == 'preparation':
                        cfg['florid'] = .5
                    if name == 'repeat':
                        cfg.update(meter=3,passes=2,finish='D3*3')
                    for mode in (('near','shift','thin','breath') if group=='clause' else ('reference',)):
                        yield group, name, mode, dict(cfg,study=dict(mode=mode,event=4))


def run_panel():
    import keyaudit, reader
    import physical24 as phy
    results, cases = [], {}
    unique = set()
    def example(name,r,**data):
        if name not in cases:
            cases[name] = dict(source=r['id'],**data)
    for group,name,mode,cfg in configs():
        if mode == 'near':
            base = None
        uid = [name,cfg['seed'],cfg['instrument'],mode]
        result = dict(id=uid, group=group)
        results.append(result)
        try:
            p = reader.chains(**cfg)
        except reader.NoReading as exc:
            result.update(declined=str(exc.args[-1][-1].get('reason',exc))[:210])
            continue
        midi = reader.verified23(p)
        decoded = keyaudit.decode(midi)
        report = phy.analyze(p, decoded, clauses=[4] if group=='clause' else [])
        assert reader.verified23(p) == midi
        json.dumps(report,allow_nan=False)
        trace = p['round023']
        summary = report['summary']
        assert len(report['contacts']) == len(p['actions']) == len(decoded[0])
        assert all(r['action']==j for j,r in enumerate(report['contacts']))
        notes = report['contacts']
        assert not summary['missing']
        for contact in notes:
            if contact['transfer']:
                example('transfer',result,contact=contact)
        result.update(sha256=trace['sha256'], unique=trace['sha256'] not in unique,
                      contacts=summary['contacts'], transfers=summary['transfers'], joins=summary['joins'],
                      held_inner=summary['held_inner'], moving_inner=summary['moving_inner'],
                      nonexact=summary['unresolved_exact'])
        unique.add(trace['sha256'])
        for j in report['joins']:
            right = j['R']
            if right['continuing_inner'] and right['reposition']:
                example('inner',result,join=j,held=[notes[k] for k in right['held_actions']])
            if right['reattacked']:
                example('reattacked',result,join=j)
            if right['late_fill']:
                example('late_fill',result,join=j)
        if group == 'mechanics':
            travel = [(i,j['L']['bass_travel']) for i,j in enumerate(report['joins']) if abs(j['motion'])>12]
            result.update(leaps=len(travel), max_R_speed=summary['R']['peak_speed_keys_s'],
                          max_L_speed=summary['L']['peak_speed_keys_s'])
            if travel:
                i,tightest = min(travel,key=lambda x:x[1]['margin_ms'])
                result['tightest'] = tightest
                result['leap_margins'] = [z['margin_ms'] for _,z in travel]
                result['leap_reuses'] = sum(z['fingers'][0]==z['fingers'][1] for _,z in travel)
                example('leap',result,join=report['joins'][i],contact=notes[tightest['action']])
            continue
        if mode == 'near':
            base, digest = report, trace['sha256']
        if base is None:
            result['no_base'] = True
            continue
        j = report['joins'][3]
        observed = j['R']
        basic = phy.guard(base,report,4)
        strict = phy.guard(base,report,4,strict=True)
        assert strict['passed'] == (basic['passed'] and basic['same_fingers'])
        if mode == 'near':
            assert strict['passed'], strict
        before = base['joins'][3]['R']
        result.update(changed=digest != trace['sha256'], selected=trace['details']['selected'],
                      heard=j['choice'], breath=observed['breath'], reduced=basic['reduced'],
                      gap_ms=observed['gap_ms'], margin_ms=observed['min_margin_ms'],
                      prior_margin_ms=before['min_margin_ms'], refingered=len(basic['refingered']),
                      errors=basic['errors'], risks=basic['risks'], strict=strict['passed'],
                      earlier_finger=not basic['same_fingers'])
        attempt = trace['details'].get('attempts',{}).get(mode,{})
        if 'declined' in attempt:
            result['reason'] = attempt['declined']
        if result['changed']:
            sample = dict(original=base['joins'][3],proposal=j,guard=basic)
            if 'held_key' in basic['errors']:
                example('lost_hold',result,**sample)
            if basic['refingered']:
                example('refingered',result,**sample)
            if strict['passed']:
                if observed['breath']:
                    example('breath',result,**sample)
                if basic['reduced']:
                    example('reduced',result,**sample)
    return dict(results=results, cases=cases)


def summarize(panel):
    rows = panel['results']
    unique = [r for r in rows if r.get('unique')]
    report = dict(archive=DIGEST, attempted=len(rows),declined=sum('declined' in r for r in rows),
                  unique=len(unique), fields={k:sum(r[k] for r in unique) for k in
                  ('contacts','transfers','joins','held_inner','moving_inner','nonexact')})
    report['clauses'] = {}
    for arm in ('shift','thin','breath','all'):
        group = [r for r in rows if r['group']=='clause' and r['id'][-1]!='near'
                 and (arm=='all' or r['id'][-1]==arm)]
        changed = [r for r in group if r.get('changed')]
        basic = [r for r in changed if not r['errors']]
        strict = [r for r in basic if r['strict']]
        shorter = [r for r in changed if None not in (r['margin_ms'],r['prior_margin_ms'])
                   and r['margin_ms'] < r['prior_margin_ms']]
        report['clauses'][arm] = dict(attempted=len(group), changed=len(changed), guarded=len(basic),
            strict=len(strict), unchanged_fingers=sum(not r['earlier_finger'] for r in changed),
            refingered=sum(bool(r['refingered']) for r in changed),
            errors=Counter(e for r in changed for e in r['errors']),
            heard=Counter(r['heard'] for r in changed), tighter=len(shorter),
            distinct_strict=len(set(r['sha256'] for r in strict)),
            strict_breath=sum(r['breath'] for r in strict), strict_reduced=sum(r['reduced'] for r in strict))
    report['mechanics'] = {}
    for name in STUDIES:
        group = [r for r in rows if r['id'][0]==name]
        passed = [r for r in group if 'sha256' in r]
        margins = [x for r in passed for x in r.get('leap_margins',[])]
        report['mechanics'][name] = dict(attempted=len(group), verified=len(passed),
            moving_inner=sum(r['moving_inner'] for r in passed), leaps=len(margins),
            same_finger=sum(r.get('leap_reuses',0) for r in passed),
            smallest_margin_ms=min(margins,default=None), under_10_ms=sum(q<10 for q in margins))
    return report


def isolated(study='panel'):
    OUT.mkdir(parents=True, exist_ok=True)
    assert sha256(ARCHIVE.read_bytes()).hexdigest() == DIGEST
    env = dict(os.environ, OPENBLAS_NUM_THREADS='1', VECLIB_MAXIMUM_THREADS='1', OMP_NUM_THREADS='1')
    with TemporaryDirectory(dir=OUT) as tmp:
        folder = Path(tmp)
        with ZipFile(ARCHIVE) as z:
            z.extractall(folder)
        meta = json.loads((folder/'r023/manifest.json').read_bytes())
        files = {p.relative_to(folder).as_posix():sha256(p.read_bytes()).hexdigest()
                 for p in folder.rglob('*') if p.is_file() and p != folder/'r023/manifest.json'}
        assert files == meta['files']
        assert meta['sha256'] == sha256(json.dumps(files,sort_keys=True).encode()).hexdigest()
        cmd = [sys.executable,'-IB',str(HERE/(study+'.py')),'--inside']
        return json.loads(check_output(cmd,cwd=folder,text=True,env=env))


def main():
    data = isolated()
    stats = summarize(data)
    (OUT/'panel.json').write_text(json.dumps(data,indent=1,allow_nan=False)+'\n')
    (HERE/'results.json').write_text(json.dumps(dict(**stats, examples=data['cases'],
          rows_sha256=sha256((OUT/'panel.json').read_bytes()).hexdigest()),indent=1,allow_nan=False)+'\n')
    print(json.dumps(stats,indent=1))


if __name__ == '__main__':
    if sys.argv[1:] == ['--inside']:
        sys.path[:0] = [str(Path.cwd()),str(HERE)]
        print(json.dumps(run_panel(),allow_nan=False))
    else:
        main()
