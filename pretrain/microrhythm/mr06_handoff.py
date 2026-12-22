"""Pack MR06 from the exact MR05 release and check an isolated unpacked replay.

Run from the checkout root with .venv/bin/python -B pretrain/microrhythm/mr06_handoff.py
Only local/rhythm/mr06-handoff receives files. The Python adapter below is
assembled with the original MR06 placement functions at build time.
"""
from pathlib import Path
from hashlib import sha256
import json
import subprocess
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
RHYTHM = HERE.parents[1]/'local/rhythm'
BASE = RHYTHM/'micro-05'
MUSIC = RHYTHM/'micro-06'
OUT = RHYTHM/'mr06-handoff'
ZIP = OUT/'Continuo-MR06-Free.zip'


def read(path):
    return json.loads(path.read_text())


def encode(x):
    return (json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()


def digest(data):
    return sha256(data).hexdigest()


ADAPTER = r'''"""MR06. Run inside the extracted directory in a dedicated single-threaded process."""
from pathlib import Path
from hashlib import sha256
import argparse
import json
import math
import sys

if not __debug__:
    raise RuntimeError('The inherited validators require assertions. Omit -O.')
if Path.cwd().resolve()!=Path(__file__).resolve().parent:
    raise RuntimeError('Run with cwd set to the unpacked player directory.')

import assess10, figcheck, grips04, keyaudit, priority_runtime, sonority9, sound19, substitution15, voice15

# INSERT_PLACEMENT


class Rejected(RuntimeError):
    """No complete validated take. A failed take is never exported as MIDI."""
    def __init__(self,attempts):
        self.attempts = attempts
        super().__init__('No passing performance: '+json.dumps(attempts,default=_scalar))


def _scalar(v):
    return v.tolist()


def preset(uid):
    """Independent editable configuration for one printed exercise, including style."""
    return json.loads(Path('exercises.json').read_text())[str(uid)]


def _score_id(config):
    # Exact transcriptions get additional checks even if the seed or style changes.
    for uid,e in json.loads(Path('exercises.json').read_text()).items():
        if (config['text']==e['text'] and config.get('key','C')==e['key']
                and config.get('meter',3)==e['meter'] and config.get('passes',1)==1
                and not config.get('finish') and not config.get('bass')):
            return uid
    return None


def _require(condition,why):
    if not condition:
        raise ValueError(why)


def _check(piece,midi,uid,log):
    """Check the exported physical actions, independent figures and inherited tests."""
    notes,tempos,ppq = decoded = keyaudit.decode(midi)
    _require(ppq==960 and len(set(notes))==len(notes),'unexpected MIDI format or duplicates')
    expected = sorted((round(x['on']*ppq),round(x['end']*ppq),x['m'],
                       0 if x['bass'] else 2 if x['hand']=='R' else 1) for x in piece['actions'])
    _require(notes==expected,'committed contacts differ from MIDI')
    _require([(a,m) for a,b,m,h in notes if h==0]==
             [(round(t*ppq),m) for m,t,d,x in piece['bass']],'written bass mismatch')
    log['contacts'] = len(notes)
    log['stage'] = 'hand and key reset'
    _require(keyaudit.scan(*decoded)['passed'],'physical key audit')
    _require(substitution15.verify(*decoded,piece['fingering']['assignments']),'continuous fingering')
    log['stage'] = 'literal figures'
    written = figcheck.check(piece['expanded'],piece['sig'],piece['events'],.01)
    _require(written['bass']['pitches_and_onsets_match'] and not written['misses'],'literal figures')
    log['literal_hits'] = written['hits']
    log['stage'] = 'committed gestures'
    right = {(a,m):b for a,b,m,h in notes if h==2}
    n_lines = n_grips = 0
    for row in piece['voicelines']:
        if row.get('type') in MELODIC and row.get('family')!='plain':
            for j,(t,m) in enumerate(zip(row['onsets'],row['keys'],strict=True)):
                _require((t,m) in right or (j==0 and any(k==m and a<t<b
                         for (a,k),b in right.items())),'missing melodic contact')
            n_lines += 1
        if 'mr04' in row:
            for t,u,m in row['mr04']['contacts']:
                _require((t,m) in right,'missing MR04 contact')
        if 'grip04' in row:
            g = row['grip04']
            contacts = [(a,right[a,m],tag) for a,b,m,h,tag,_ in g['proposal'] if h=='R']
            if g['id'] in ('fr-a-207','fr-a-208','it-gas-3','it-gas-4'):
                _require(max(a for a,b,k in contacts)<min(b for a,b,k in contacts if k!='grip04'),
                         'lost overlapping contact')
            n_grips += 1
    log.update(melodic=n_lines,chord_touches=n_grips)
    log['stage'] = 'harmony, preparation and cadence'
    checks = log['checks'] = dict(assess10.validate(midi,piece))
    _require(not any(checks.get(k) for k in ('missing','hard','cadential_gaps','under_145ms',
                                             'reset_under_48ms')),'harmony or physical failure')
    _require(not piece['counterpoint']['unprepared'],'unprepared motion')
    summary = sonority9.analyze(midi,piece)['summary']
    _require(not summary['unresolved'] and not summary['unprepared'],'failed prepared resolution')
    log['stage'] = 'score-specific'
    if uid=='38':
        _require(not sound19.inspect(notes,ppq)['alerts'],'3.8 sixths or terminal check')
    if uid=='312':
        for t in (19,43):
            _require(not any(h==2 and a<ppq*(t+2) and b>ppq*t and m%12==7 for a,b,m,h in notes),
                     '3.12 doubled G')
    if uid=='51c':
        slots = piece['structure']
        held = []
        for i,s in enumerate(slots):
            if s['text']!='4':
                continue
            t,u = round(ppq*s['t']),round(ppq*(s['t']+s['d']))
            pc4 = s['degrees'][4]
            pc3 = slots[i+1]['degrees'][3]
            pair = [(m,n) for (a,m),b in right.items() if a<t and b==u and m%12==pc4
                    for n in (m-1,m-2) if n%12==pc3 and (u,n) in right]
            _require(pair,'5.1c missing exact held fourth and third')
            held.append([i,*pair[0],u])
        log['held'] = held
        _require(len(held)==summary['prepared']==summary['resolutions']==14,'5.1c count')
    log['stage'] = 'coverage'
    clock = keyaudit.clock(tempos)
    weak = log['weak'] = []
    for i,s in enumerate(piece['structure']):
        t,u = round(ppq*s['t']),round(ppq*(s['t']+s['d']))
        for pc in s['must']:
            spans = sorted((max(t,a),min(u,b)) for a,b,m,h in notes
                           if h and m>s['b'] and m%12==pc and a<u and t<b)
            last = t
            length = 0
            for a,b in spans:
                if b>last:
                    length += clock(b)-clock(max(a,last))
                last = max(last,b)
            ratio = length/(clock(u)-clock(t))
            if ratio<.2:
                weak.append(dict(slot=i,pc=pc,share=ratio))
    _require(not weak and not summary['weak'],'explicit figure below 20 percent coverage')
    log['stage'] = 'accepted'


def perform(text, *, mode='auto', style='unspecified', **score):
    """Return the validated piece with piece['mr06'] describing both attempts if needed."""
    if mode not in ('auto','free','earlier'):
        raise ValueError('mode must be auto, free or earlier')
    if style not in ('unspecified','sarabande','allemande','gavotte','courante','gigue',
                     'prelude','air','chaconne','sicilienne'):
        raise ValueError('Use a canonical style from RUN-MR06.md')
    if (score.get('right','ornaments')!='ornaments' or score.get('instrument','harpsichord')!='harpsichord'
            or not score.get('guarded',True) or score.get('rh_options')):
        raise ValueError('This adapter is for guarded ornaments with the mixed continuo school')
    config = dict(score,text=text)
    config.setdefault('seed',19)
    uid = _score_id(config)
    attempts = []
    rt = priority_runtime
    saved = rt.enabled,rt.style,rt.trace,rt.adjust
    try:
        for which in (('free','earlier') if mode=='auto' else (mode,)):
            rt.enabled,rt.style,rt.trace = True,style,[]
            rt.adjust = adjust('free') if which=='free' else original
            log = dict(mode=which,stage='performance',passed=False)
            attempts.append(log)
            try:
                piece = grips04.perform(**config)
                log['stage'] = 'MIDI'
                midi = assess10.encode(piece)
                log['sha256'] = sha256(midi).hexdigest()
                _check(piece,midi,uid,log)
            except (AssertionError,ValueError,RuntimeError,KeyError,voice15.Blocked) as exc:
                log['reason'] = f'{type(exc).__name__}: {exc}'[:900]
                continue
            log['passed'] = True
            piece['mr06'] = dict(exercise=uid,mode=which,requested=mode,style=style,seed=config['seed'],
                                  attempts=attempts,sha256=log['sha256'])
            return piece
        raise Rejected(attempts)
    finally:
        rt.enabled,rt.style,rt.trace,rt.adjust = saved


def encode(piece):
    """Export only a validated take. Reject any change to its MIDI."""
    data = assess10.encode(piece)
    _require(sha256(data).hexdigest()==piece['mr06']['sha256'],'changed after validation')
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--exercise',choices=('45','51c','44','38','312','36'))
    source.add_argument('--config',help='JSON configuration file, or - for stdin')
    parser.add_argument('--mode',choices=('auto','free','earlier'),default='auto')
    parser.add_argument('--midi',type=Path,required=True)
    parser.add_argument('--performance',type=Path)
    opt = parser.parse_args()
    if opt.exercise:
        cfg = preset(opt.exercise)
    elif opt.config=='-':
        cfg = json.load(sys.stdin)
    else:
        cfg = json.loads(Path(opt.config).read_text())
    if opt.midi.exists() or (opt.performance and
            (opt.performance.exists() or opt.performance.resolve()==opt.midi.resolve())):
        parser.error('Choose new, distinct output files')
    try:
        p = perform(mode=opt.mode,**cfg)
    except Rejected as exc:
        print(json.dumps(dict(rejected=True,attempts=exc.attempts),default=_scalar))
        return 2
    data = encode(p)
    if opt.performance:
        with opt.performance.open('x') as out:
            json.dump(p,out,default=_scalar,allow_nan=False)
    with opt.midi.open('xb') as out:
        out.write(data)
    print(json.dumps(p['mr06'],default=_scalar,allow_nan=False))
    return 0


if __name__=='__main__':
    sys.exit(main())
'''

GUIDE = """# MR06 · Private ornament player for main

This is a self-contained MIDI study. Use a fresh directory and a dedicated single-threaded Python process with Python 3.14 and NumPy 2.4.2. The archive contains the complete frozen MR05 player. Its README.md still describes MR05. Start MR06 here.

## Command line

From the unpacked directory, with the project virtual environment's Python available:

~~~sh
python -B mr06.py --exercise 45 --midi example.mid --performance example.json
python -B mr06.py --exercise 36 --midi returning.mid
~~~

Use a new file name for each output. The optional performance JSON includes actions, voicings, fingering, model decisions and the MR06 receipt. The JSON receipt on stdout names the accepted mode, MIDI digest and attempts. Exit 2 with a rejected receipt means no take passed. No MIDI is written for it. An invalid invocation or unavailable dependency can also exit nonzero. Check the exit status before consuming the result.

## Integration with main

Use an independent child process with the unpacked directory as cwd. Keep the main process and its player imports untouched. This example takes a configuration dictionary assembled by the caller. Supply absolute paths for files outside the unpacked folder.

~~~python
import json, subprocess, sys
from pathlib import Path

def render_mr06(engine_dir, config, destination):
    output = Path(destination).resolve()
    run = subprocess.run(
        [sys.executable, '-B', '-E', '-s', 'mr06.py', '--config', '-',
         '--mode', 'auto', '--midi', str(output)],
        cwd=engine_dir, text=True, input=json.dumps(config), capture_output=True)
    if run.returncode:
        raise RuntimeError(run.stdout or run.stderr)
    return json.loads(run.stdout)
~~~

The six editable **exercises.json** entries are complete input dictionaries for this API. Their keys are 45, 51c, 44, 38, 312 and 36 in listening order. For a new input use --config with a JSON file path or stdin via a single dash. Pass mode on the command line only. Here is a short example.

~~~json
{"text":"6 6 6 6 6 53","bass":"G3 F3 E3 D3 C3 G2","key":"G","meter":"4/4","bpm":78,"seed":122201,"style":"unspecified"}
~~~

Inside the dedicated process the equivalent API is:

~~~python
from pathlib import Path
import mr06

config = mr06.preset('45')
piece = mr06.perform(**config, mode='auto')
receipt = piece['mr06']
midi_bytes = mr06.encode(piece)
~~~

* mr06.preset(uid) returns a fresh dict. mr06.perform(text, *, mode='auto', style='unspecified', **score) returns the usual piece dict plus mr06 metadata. mr06.encode(piece) returns bytes after checking the accepted digest. mr06.Rejected.attempts contains failed attempts when no mode passes.
* Supported score inputs follow the bundled play.perform signature. The intended surface uses text, optional separate bass, key, meter, bpm, seed, passes, finish, timing and title. Durations are in quarter notes. Use a meter string to retain the denominator. The adapter requires the guarded harpsichord mixed continuo school with right='ornaments' and no custom rh_options. Styles are unspecified, sarabande, allemande, gavotte, courante, gigue, prelude, air, chaconne and sicilienne. Titles have no effect on style.
* auto tries free first. If a performance or musical validation fails it reruns the earlier MR05 setting once, using the identical prompt, style, seed and clocks. free and earlier test their respective settings alone. There is no seed search or repair of exported notes. Unexpected programming or input errors can propagate. The code restores the temporary process settings in a finally block. Do not use Python optimization flags, which disable inherited checks.
* This is the legacy fixed-plan path through grips04.perform, play.perform(right='ornaments') and voice20.Player.decide14. The free change affects only head 1, where it preserves the opportunity to play plainly, lifts a negative entry adjustment and considers the highest eligible rank and time since prior committed gestures. MR05 head 2 and the existing clocks remain unchanged. Timing and attack context later in a performance can diverge. No weights were refit.
* **Reader paths are separate.** reader.chains and the main checkout's reader.reentry, reader.answers and reader.sustain use a changing path. The fixed-plan comparisons do not apply to those readers. The adapter deliberately rejects right='reading'. Do not copy these older player modules over the main tree or import two players in one interpreter. A reader port would need its own eligible-site comparison using only available plans, protection of ties and landings, and matched MIDI checks.

## Validation and limits

Checks use decoded MIDI, the saved actions, key reset and hands, continuous fingering, literal members, preparations, cadential steps, actual gesture contacts and at least 20% coverage of each explicit pitch class. This is an engineering threshold. Exact published transcriptions trigger additional checks for 3.8, 3.12 and 5.1c, including the fourteen fourth-to-third ties in 5.1c. Changing the score text, meter or key may remove those score-specific checks. A passing take is not a judgment about historical style or musical quality.

The 3.6 free take leaves A sounding for only 18.18% of slot 19, so auto returns the earlier passing take. The presets lock the accepted seeds from the study. The 4.5 and 3.12 seed 122206 trials had already failed in the earlier study. Their recorded presets use 122207. No reference MIDI is needed or bundled. MIDI playback uses the receiver's tuning. This package contains no audio sample bank.

## Sources and adaptation

Private, noncommercial study. Retain SOURCES.md, ACoRD-LICENSE.txt, PERIOD-CREDITS.json, PERIOD-LINES.md, RUN-MR01.md, RUN-MR04.md, HANDS-MR04.md, README.md and the bundled individual ledgers. The ACoRD adaptations and Couperin edition-derived weights retain the attribution, noncommercial and share-alike terms documented there. The new work adds the bounded entry adjustment, validation and replay wrapper around frozen earlier models.

The exercise prompts transcribe and expand repeats from David Schulenberg's [Figured Bass Practice](https://schulenbergmusic.org/figured-bass-practice/), exercises [page 6](https://schulenbergmusic.org/wp-content/uploads/2025/12/bc_new_exercises.pdf#page=6), [page 7](https://schulenbergmusic.org/wp-content/uploads/2025/12/bc_new_exercises.pdf#page=7), [page 9](https://schulenbergmusic.org/wp-content/uploads/2025/12/bc_new_exercises.pdf#page=9) and [page 11](https://schulenbergmusic.org/wp-content/uploads/2025/12/bc_new_exercises.pdf#page=11). Exercises 3.12 and 4.4 draw on Corelli. The book and examples remain the author's work. The chosen tempos, styles, realizations and validations are study decisions. No book PDF or worked upper parts are bundled.
"""


def references():
    """Use the published local playlist to select files, independently of actual replay."""
    configs,expected = {},{}
    with zipfile.ZipFile(MUSIC/'Schulenberg-MIDI.zip') as catalogue:
        for index,row in enumerate(read(MUSIC/'playlist.json'),1):
            uid = row['id']
            folder = MUSIC/uid
            choice = read(folder/'selected.json')
            earlier = folder/str(choice['seed'])
            source = MUSIC/Path(row['mp3']).parent
            assert source in (folder/'free',earlier)
            mode = 'free' if source==folder/'free' else 'earlier'
            cfg = read(earlier/'audit.json')
            assert cfg['midi']==choice['sha256']
            configs[uid] = dict(cfg['config'],style=cfg['style'])
            audit = read(source/'audit.json')
            assert audit['config']==cfg['config'] and audit['passed']
            data = (source/'piece.mid').read_bytes()
            assert digest(data)==audit['midi']
            entry = next(n for n in catalogue.namelist() if n.startswith(f'{index:02d} ') and 'earlier' not in n)
            assert data==catalogue.read(entry)
            expected[uid] = dict(mode=mode,sha256=digest(data),entry=entry,
                                 free=read(folder/'free/audit.json')['midi'],earlier=choice['sha256'])
    assert list(configs)==['45','51c','44','38','312','36']
    return configs,expected


def build(configs):
    previous = BASE/'Continuo-MR05-Placement.zip'
    assert digest(previous.read_bytes())==read(BASE/'live/replay.json')['sha256']
    text = (HERE/'schulenberg_space.py').read_text()
    adjustment = text[text.index('original=priority_runtime.adjust'):text.index('def run(uid,mode):')]
    adapter = ADAPTER.replace('# INSERT_PLACEMENT',adjustment)
    extra = {'mr06.py':adapter.encode(),'RUN-MR06.md':GUIDE.encode(),'exercises.json':encode(configs)}
    with zipfile.ZipFile(previous) as base:
        files = {name:base.read(name) for name in base.namelist()}
        assert all((BASE/'player'/name).read_bytes()==blob for name,blob in files.items())
    assert not set(files).intersection(extra)
    manifest = dict(mr05=digest(previous.read_bytes()),frozen_files=len(files),
                    placement_source=digest((HERE/'schulenberg_space.py').read_bytes()),
                    hashes={name:digest(blob) for name,blob in {**files,**extra}.items()})
    with zipfile.ZipFile(ZIP,'x') as z:
        for name,data in sorted({**files,**extra,'mr06-manifest.json':encode(manifest)}.items()):
            assert not Path(name).is_absolute() and '..' not in Path(name).parts
            item = zipfile.ZipInfo(name,date_time=(2026,12,22,0,0,0))
            item.external_attr = 0o644<<16
            z.writestr(item,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)
    (OUT/'RUN-MR06.md').write_text(GUIDE)
    (OUT/'exercises.json').write_bytes(encode(configs))
    return manifest

# Each verified command is a separate interpreter. Deny socket operations,
# subprocesses and reads of checkout inputs outside the unpacked directory.
ISOLATE = r"""
import os,sys
from pathlib import Path
root=Path.cwd().resolve()
project=Path(sys.argv.pop(1)).resolve()
def isolate(event,args):
    if event.startswith(('socket.', 'subprocess.')):
        raise PermissionError(event)
    if event=='open' and isinstance(args[0],(str,bytes)):
        path=Path(os.fsdecode(args[0])).resolve()
        if path.is_relative_to(project) and not (path.is_relative_to(root) or path.is_relative_to(project/'.venv')):
            raise PermissionError('outside unpacked tree: '+str(path))
sys.addaudithook(isolate)
sys.path.insert(0,str(root))
"""

CLI = ISOLATE + """
import mr06
sys.exit(mr06.main())
"""

API = ISOLATE + """
import json,hashlib
import mr06,grips04,adapter,grace_runtime,priority_runtime,voice20
def state():
    return (priority_runtime.enabled,priority_runtime.trace,priority_runtime.style,priority_runtime.adjust,
            adapter.ARM,grace_runtime.enabled,grace_runtime.use_prior,voice20.Player.project)
before=state()
cfg=mr06.preset('36')
try:
    mr06.perform(**cfg,mode='free')
except mr06.Rejected as exc:
    assert exc.attempts[-1]['stage']=='coverage'
else:
    raise AssertionError('3.6 free take passed')
assert state()==before
p=mr06.perform(**cfg,mode='earlier')
assert state()==before
assert p['mr06']['mode']=='earlier'
try:
    mr06.perform(**cfg,right='reading')
except ValueError:
    pass
else:
    raise AssertionError('reader was incorrectly accepted')
assert state()==before
print(json.dumps(dict(settings_restored=True,reader_rejected=True,earlier_36=hashlib.sha256(mr06.encode(p)).hexdigest())))
"""


def verify(expected,manifest):
    report = dict(archive=ZIP.name,sha256=digest(ZIP.read_bytes()),mr05=manifest['mr05'],
                  frozen_files=manifest['frozen_files'],cases={})
    def save():
        (OUT/'replay.json').write_bytes(encode(report))
    save()
    with tempfile.TemporaryDirectory(dir=OUT) as tmp, zipfile.ZipFile(ZIP) as z:
        assert z.testzip() is None
        z.extractall(tmp)
        root = Path(tmp)
        assert read(root/'mr06-manifest.json')==manifest
        for name,sha in manifest['hashes'].items():
            assert digest((root/name).read_bytes())==sha
        def command(code,args=(),stdin='',status=0):
            proc = subprocess.run([sys.executable,'-IB','-c',code,str(HERE.parents[1]),*args],
                                  text=True,input=stdin,cwd=tmp,capture_output=True)
            if proc.returncode!=status:
                report['problem']=dict(args=args,returncode=proc.returncode,stderr=proc.stderr,stdout=proc.stdout)
                save()
                raise RuntimeError(report['problem'])
            return json.loads(proc.stdout)
        for uid,ref in expected.items():
            log = command(CLI,['--exercise',uid,'--midi',uid+'.mid','--performance',uid+'.json'])
            data = (root/(uid+'.mid')).read_bytes()
            matched = log['sha256']==digest(data)==ref['sha256']
            report['cases'][uid] = dict(reference=ref,matched=matched,receipt=log)
            save()
            print(uid,log['mode'],matched,log['sha256'],flush=True)
            assert matched and log['mode']==ref['mode'] and log['exercise']==uid
            assert read(root/(uid+'.json'))['mr06']==log
            assert log['attempts'][0]['sha256']==ref['free']
            assert log['attempts'][-1]['passed']
            if uid=='36':
                assert len(log['attempts'])==2 and log['attempts'][0]['stage']=='coverage'
                assert log['attempts'][0]['weak'][0]['slot']==19
            else:
                assert len(log['attempts'])==1
        check = command(CLI,['--exercise','36','--mode','free','--midi','blocked.mid'],status=2)
        assert check['rejected'] and not (root/'blocked.mid').exists()
        report['rejection_no_midi'] = True
        report['api'] = command(API)
        assert report['api']['earlier_36']==expected['36']['sha256']
        config = dict(text='6 6 6 6 6 53',bass='G3 F3 E3 D3 C3 G2',key='G',
                      meter='4/4',bpm=78,seed=122201,style='unspecified')
        other = command(CLI,['--config','-','--midi','custom.mid'],json.dumps(config))
        assert other['sha256']==digest((root/'custom.mid').read_bytes()) and other['exercise'] is None
        report['stdin_smoke'] = other
        report['checks'] = dict(exact=len(expected),held=len(report['cases']['51c']['receipt']['attempts'][-1]['held']))
        for k in ('explicit','cadential_steps'):
            report['checks'][k]=sum(v['receipt']['attempts'][-1]['checks'][k] for v in report['cases'].values())
        save()
    print(report['sha256'],report['checks'])


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Omit -O for release verification')
    OUT.mkdir(exist_ok=True,parents=True)
    configs,expected = references()
    pack = build(configs)
    verify(expected,pack)
