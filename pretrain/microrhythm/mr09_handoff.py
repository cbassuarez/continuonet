"""Assemble the accepted MR09 fixed-plan policy and replay the isolated package.

.venv/bin/python -B pretrain/microrhythm/mr09_handoff.py
Only local/rhythm/mr09-handoff receives files. Source studies stay read-only.
"""
from pathlib import Path
from hashlib import sha256
import ast
import os
import shutil
import json
import subprocess
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RHYTHM = ROOT/'local/rhythm'
MR06 = RHYTHM/'mr06-handoff'
MR07 = RHYTHM/'micro-07'
MR09 = RHYTHM/'micro-09'
OUT = RHYTHM/'mr09-handoff'
ZIP = 'Continuo-MR09-Cadences.zip'
CASES = ('51c','312','44','38','36','45')


def read(p):
    return json.loads(p.read_bytes())


def encode(x):
    return (json.dumps(x,indent=2,ensure_ascii=False,allow_nan=False)+'\n').encode()


def digest(blob):
    return sha256(blob).hexdigest()


def select(module,*names):
    text=(HERE/(module+'.py')).read_text()
    functions={node.name:ast.get_source_segment(text,node)
               for node in ast.parse(text).body if isinstance(node,ast.FunctionDef)}
    return '\n\n\n'.join(functions[n] for n in names)+'\n'


def replace(src,*pairs):
    for a,b in pairs:
        assert src.count(a)==1, (a,src.count(a))
        src=src.replace(a,b)
    return src


HEADER = r'''"""MR09. Call apply after projecting the fixed-plan slot, before grips and commit.

No player imported here. Two checksum-locked files beside this module.
The inherited player supplies Engine. See README.md and the replay harness.
"""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from statistics import mean
from typing import NamedTuple
import json,math
import numpy as np

if not __debug__:
    raise RuntimeError('The keyboard validators need assertions. Omit -O.')

TASKS=('pitch','rhythm')
BOOKS=('ganassi','ortiz','dallacasa','bovicelli','rognoni')
HASHES=__HASHES__


class Engine(NamedTuple):
    cadence9: object
    poly10: object
    priority_runtime: object
    grips04: object
    grace_clock: object
    grace_runtime: object
    adapter: object


@lru_cache(None)
def _read(name):
    data=Path(__file__).resolve().with_name(name).read_bytes()
    if sha256(data).hexdigest()!=HASHES[name]:
        raise ValueError('MR09 model mismatch: '+name)
    return json.loads(data)


def _trained():
    return _read('rules09.json')


def _weights():
    return _read('balance07.json')
'''

API = r'''
def repertoire():
    """The fit sees 42 cadences. A continuation beyond arrival excludes a route."""
    rows=_cadences()
    return dict(rows=len(rows),excluded_tails=sorted(r['id'] for r in rows.values() if r['tail']))


def candidates(tonic,start,span,*,register=(48,84)):
    """Rank complete cadence routes. Times in seconds, MIDI keys, no hand checks."""
    if not math.isfinite(span) or span<=0:
        raise ValueError('Expected a finite positive span in seconds')
    rows=_cadences()
    return [dict(opt,path=list(opt['path'])) for opt in _choices(tonic,start,span,register=register)
            if not rows[opt['book'],opt['id']]['tail']]


def apply(player,i,events,*,engine,genre='unspecified',mode='cadence'):
    """Return a proposal. It can update player.log[-1], never the keybed.

    cadence = accepted automatic side and complete extension
    shake   = MR07 automatic side and shake only
    off     = preserve the host proposal
    """
    if mode=='off':return events
    if mode not in ('shake','cadence'):raise ValueError(mode)
    if (player.school!='continuo' or getattr(player,'reading21',False) or
            player.env.reading or player.env.organ or not player.env.guarded):
        return events
    base=_offer(player,i,events,genre,'auto',engine)
    return _place(player,i,base,engine) if mode=='cadence' else base


def verify(piece,decoded):
    """Check actual right-hand contacts in keyaudit.decode output after commit."""
    notes,_,ppq=decoded
    assert ppq==960
    right={(a,k):b for a,b,k,hand in notes if hand==2}
    joins=[]
    for line in piece['voicelines']:
        hit=line.get('close07',{})
        if hit.get('result')!='played':continue
        for t,k in zip(hit['onsets'],hit['keys'],strict=True):
            assert right[t,k]>t
        assert right[t,k]>=hit['end']
        if 'clausula09' not in line:continue
        h=line['clausula09']
        i=h['slot'];end=h['boundary'];target=h['destination']
        a=h['onsets'];m=h['keys'];n=len(h['earlier'])
        assert a==hit['onsets'] and m==hit['keys'] and end==hit['end']
        assert a[:n]==h['earlier'] and m[:n]==h['earlier_keys']
        assert piece['structure'][i+1]['voicing'][h['rank']]==target
        assert line['heard20']['attacks']>=len(m)
        actual=[(x,right[x,k],k) for x,k in zip(a+[end],m+[target],strict=True)]
        opt=h['source_choice']
        row=_cadences()[opt['book'],opt['id']]
        assert opt['purpose']=='cadence' and not row['tail'] and row['path']==opt['path']
        assert [k for x,u,k in actual[n-1:]]==opt['pitches']==[step(target,s) for s in row['path']]
        assert len(opt['pitches'])==len(row['reference'])==row['arrival']+1
        assert actual[-2][1]==end and actual[-1][1]>end
        assert all(right[x,k]==u for x,u,k,*_ in h['extension'])
        assert all(any(x==a and k==pitch and b>=min(u,end) for a,b,pitch,_ in notes)
                   for x,u,k in h['held_at_start'])
        joins.append(dict(slot=i,id=opt['id'],book=opt['book'],actual=actual))
    assert len(joins)==sum('clausula09' in v for v in piece['voicelines'])
    return joins
'''


def portable():
    assets={'rules09.json':(MR09/'rules-model.json').read_bytes(),
            'balance07.json':(MR07/'balance.json').read_bytes()}
    header=HEADER.replace('__HASHES__',repr({n:digest(b) for n,b in assets.items()}))
    score=select('passaggi','ratio','clip','events','logp','value','score','step','choices')
    score=score.replace('trained()','_trained()').replace('def choices(','def _choices(')
    score=replace(score,('path=x,after=after','path=list(x),after=after'))
    roles=select('closing_roles','instruction','options').replace('passaggi.BOOKS','BOOKS')
    roles=roles.replace('passaggi.choices(', '_choices(').replace('def options(', 'def routes(')
    side=select('close_balance','features','probability')
    offer=select('close_policy','balance','offer')
    offer=replace(offer,
        ('def balance(p,ev,genre,side):','def _balance(p,ev,genre,side,c):'),
        ('priority_runtime.signature','c.priority_runtime.signature'),
        ('profile=weights()','profile=_weights()'),
        ('def offer(p,i,events,genre,side):','def _offer(p,i,events,genre,side,c):'),
        ('info=balance(p,ev,genre,side)','info=_balance(p,ev,genre,side,c)'))
    for mod in ('poly10','cadence9','grips04','grace_runtime','grace_clock','adapter'):
        offer=offer.replace(mod+'.','c.'+mod+'.')
    place=select('clausula_live','cadences','permissible','place')
    place=replace(place,('passaggi.trained()','_trained()'),
        ('def place(p,i,events):','def _place(p,i,events,c):'),
        ('def permissible(slot,arrival,dest,keys,steps):','def _permissible(c,slot,arrival,dest,keys,steps):'),
        ('not permissible(slot,','not _permissible(c,slot,')).replace('cadences()','_cadences()')
    text='\n\n'.join([header,score,roles,side,offer,place,API])
    compile(text,'mr09.py','exec')
    return {**assets,'mr09.py':text.encode()}


# A single static insertion in a disposable copy of the legacy engine. It
# accepts an explicit callback per player via play.perform(rh_options=...).
# It uses the parent's projection first, exactly as the original study did.
PROJECT = """    def project(self,i,events,quiet,mode):
        out=super().project(i,events,quiet,mode)
        if self.project09 is None:return out
        return self.project09(self,i,out,quiet)
"""

RUNNER = r'''"""One isolated process per take. Usage: python -B replay09.py"""
from pathlib import Path
from hashlib import sha256
import argparse
import json
import os
import subprocess
import sys

if not __debug__:
    raise RuntimeError('The player requires assertions. Omit -O.')
BASE=Path(__file__).resolve().parent
ENGINE=BASE/'engine'


def digest(data):return sha256(data).hexdigest()


def read(name):return json.loads((BASE/name).read_bytes())


def check_archive():
    manifest=read('manifest.json')
    for name,sha in manifest['files'].items():
        if digest((BASE/name).read_bytes())!=sha:raise ValueError('Changed file: '+name)
    return manifest


def worker():
    # The historical player loads its own model names relative to the
    # engine. The caller never changes directory or imports player modules.
    assert Path.cwd().resolve()==ENGINE
    if os.getenv('MR09_VERIFY_TREE'):
        project=Path(os.environ['MR09_VERIFY_TREE']).resolve()
        def audit(event,args):
            if event.startswith(('socket.','subprocess.')):raise PermissionError(event)
            if event=='open' and isinstance(args[0],(str,bytes)):
                path=Path(os.fsdecode(args[0])).resolve()
                if path.is_relative_to(project) and not (path.is_relative_to(BASE)
                        or path.is_relative_to(project/'.venv')):
                    raise PermissionError('External checkout access: '+str(path))
        sys.addaudithook(audit)
    sys.path[:0]=[str(BASE/'parts'),str(ENGINE)]
    import adapter,assess10,grace_clock,grace_runtime,grips04,keyaudit,mr06,play
    import cadence9,poly10,priority_runtime,voice20,mr09,sonority9
    job=json.load(sys.stdin)
    cfg=job['config']
    uid=mr06._score_id(cfg)
    mode=job['mode']
    style=job['style']
    placement=job['placement']
    if mode not in ('off','shake','cadence') or placement not in ('free','earlier'):
        raise ValueError('Unknown setting')
    if (cfg.get('right','ornaments')!='ornaments' or cfg.get('instrument','harpsichord')!='harpsichord'
            or not cfg.get('guarded',True) or cfg.get('rh_options') or cfg.get('seconds') is not None):
        raise ValueError('Use a complete guarded harpsichord continuo plan')
    if style not in ('unspecified','sarabande','allemande','gavotte','courante','gigue',
                     'prelude','air','chaconne','sicilienne'):
        raise ValueError('Unknown MR06 genre')
    host=mr09.Engine(cadence9,poly10,priority_runtime,grips04,grace_clock,grace_runtime,adapter)
    def projected(player,i,events,quiet):
        out=mr09.apply(player,i,events,engine=host,mode=mode,genre=style)
        return grips04.choose(player,i,out,quiet)
    # The earlier player uses these process-local controls. No assignment
    # to a player method, the cadence planner or the original call site.
    adapter.ARM='ornaments'
    grace_runtime.enabled=True
    grace_runtime.use_prior=False
    priority_runtime.enabled=True
    priority_runtime.style=style
    priority_runtime.trace=[]
    priority_runtime.adjust=mr06.adjust('free') if placement=='free' else mr06.original
    original=voice20.Player.project,cadence9.plan,grips04.choose
    p=play.perform(**dict(cfg,rh_options={'project09':projected}))
    assert original==(voice20.Player.project,cadence9.plan,grips04.choose)
    data=assess10.encode(p)
    audit={}
    mr06._check(p,data,uid,audit)
    assert not audit['checks'].get('hammer_pairs') and not audit['checks'].get('no_fingering')
    assert not sonority9.analyze(data,p)['alerts']
    joins=mr09.verify(p,keyaudit.decode(data))
    attempts=[v['attempt09'] for v in p['voicelines'] if 'attempt09' in v]
    receipt=dict(study=uid,mode=mode,placement=placement,style=style,midi=digest(data),
                 joins=joins,attempts=attempts,held=audit.get('held',[]),
                 contacts=audit['contacts'],literal=audit['literal_hits'],checks=audit['checks'])
    p['mr09']=receipt
    assert assess10.encode(p)==data
    if job.get('performance'):
        with Path(job['performance']).open('x') as out:
            json.dump(p,out,allow_nan=False,default=lambda x:x.tolist())
    if job.get('midi'):
        with Path(job['midi']).open('xb') as out:out.write(data)
    print(json.dumps(receipt,allow_nan=False,default=lambda x:x.tolist()))


def perform(config,*,mode='cadence',placement='free',style='unspecified',midi=None,performance=None):
    """Run a single explicitly configured take in a dedicated child, return its receipt."""
    files=[Path(p).resolve() for p in (midi,performance) if p is not None]
    if len(files)!=len(set(files)) or any(p.exists() for p in files):
        raise FileExistsError('Choose new, distinct file names')
    path=lambda f:None if f is None else str(Path(f).resolve())
    job=dict(config=config,mode=mode,placement=placement,style=style,
             midi=path(midi),performance=path(performance))
    child=subprocess.run([sys.executable,'-IB',str(BASE/'replay09.py'),'--worker'],
                         cwd=ENGINE,text=True,capture_output=True,input=json.dumps(job,allow_nan=False))
    if child.returncode:
        raise RuntimeError(child.stderr or child.stdout)
    result=json.loads(child.stdout)
    if midi is not None:assert result['midi']==digest(Path(midi).read_bytes())
    return result


def test():
    check_archive()
    sys.path.insert(0,str(BASE/'parts'))
    import mr09
    from types import SimpleNamespace
    unchanged=[]
    for host in (SimpleNamespace(school='couperin'),
                 SimpleNamespace(school='continuo',reading21=True),
                 SimpleNamespace(school='continuo',env=SimpleNamespace(reading=True)),
                 SimpleNamespace(school='continuo',env=SimpleNamespace(reading=False,organ=True))):
        assert mr09.apply(host,0,unchanged,engine=None) is unchanged
    assert mr09.apply(None,0,unchanged,engine=None,mode='off') is unchanged
    ref=read('references.json')
    assert mr09.repertoire()==ref['repertoire']
    blocked=set(ref['repertoire']['excluded_tails'])
    rows=mr09.candidates(71,-1,2.4)
    assert rows and not any(row['id'] in blocked or row['purpose']!='cadence' for row in rows)
    assert not mr09.candidates(71,-1,.02)
    assert not mr09.candidates(40,-1,2.4)
    # A caller may edit an offered path without changing future proposals.
    rows[0]['path'].clear()
    assert mr09.candidates(71,-1,2.4)[0]['path']
    assert 'voice20' not in sys.modules
    report=dict(repertoire=mr09.repertoire(),cases={},host_imports=False)
    for uid,item in ref['cases'].items():
        summary=report['cases'][uid]={}
        for mode in ('cadence','shake','off'):
            row=perform(**item['job'],mode=mode)
            assert row['study']==uid and row['midi']==item['hashes'][mode], (uid,mode,row['midi'])
            if mode=='cadence':
                assert row['joins']==item['joins'] and row['attempts']==item['attempts']
            else:assert not row['joins'] and not row['attempts']
            summary[mode]=row
        summary['changed']=summary['cadence']['midi']!=summary['shake']['midi']
        assert summary['changed']==(uid in ('51c','312'))
        print(uid,'matched all three',len(summary['cadence']['joins']),'extensions',file=sys.stderr,flush=True)
    assert len(report['cases']['51c']['cadence']['held'])==14
    assert 'voice20' not in sys.modules
    try:perform(dict(ref['cases']['51c']['job']['config'],right='reading'))
    except RuntimeError as exc:assert 'Use a complete guarded harpsichord' in str(exc)
    else:raise AssertionError('unsupported path accepted')
    report.update(comparisons=len(ref['cases'])*3,reader_rejected=True,
                  path_guards=True,short_and_unreachable_abstain=True,success=True)
    return report


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--worker',action='store_true',help=argparse.SUPPRESS)
    cli.add_argument('--exercise',choices=tuple(read('references.json')['cases']))
    cli.add_argument('--mode',choices=['cadence','shake','off'],default='cadence')
    cli.add_argument('--midi')
    cli.add_argument('--performance')
    a=cli.parse_args()
    if a.worker:return worker()
    if a.exercise:
        check_archive()
        result=perform(**read('references.json')['cases'][a.exercise]['job'],mode=a.mode,
                       midi=a.midi,performance=a.performance)
    else:
        if a.midi or a.performance:cli.error('Choose --exercise for export')
        result=test()
    print(json.dumps(result,ensure_ascii=False,allow_nan=False))


if __name__=='__main__':main()
'''


def references():
    proofs=read(MR06/'replay.json')
    exercises=read(MR06/'exercises.json')
    ref=dict(cases={})
    for uid in CASES:
        p=MR09/'live'/uid
        row=read(p/'checks.json')
        old=MR07/'live'/uid/'auto'
        prior=read(old/'checks.json')
        assert row['passed'] and prior['passed'] and row['matched_control']
        assert row['midi']==digest((p/'piece.mid').read_bytes())
        assert row['prior']==prior['midi']==digest((old/'piece.mid').read_bytes())
        assert row['model']==digest((MR09/'rules-model.json').read_bytes())
        assert row['config']==prior['config']
        assert row['settings']==prior['settings']
        assert not any(r['raised'] for r in prior['third'])
        earlier=proofs['cases'][uid]
        assert earlier['matched'] and earlier['receipt']['mode']==row['settings']['mode']
        assert exercises[uid]==dict(row['config'],style=row['settings']['genre'])
        job=dict(config=row['config'],placement=row['settings']['mode'],style=row['settings']['genre'])
        joins=[dict(slot=j['slot'],id=j['source_choice']['id'],book=j['source_choice']['book'],
                    actual=j['actual']) for j in row['joined']]
        hashes=dict(cadence=row['midi'],shake=row['prior'],off=earlier['receipt']['sha256'])
        assert ref.setdefault('repertoire',row['cadences'])==row['cadences']
        ref['cases'][uid]=dict(job=job,hashes=hashes,joins=joins,attempts=row['attempts'])
    return ref


def build(guide):
    previous=MR06/'Continuo-MR06-Free.zip'
    assert digest(previous.read_bytes())==read(MR06/'replay.json')['sha256']
    with zipfile.ZipFile(previous) as src:
        assert not src.testzip()
        orig={'engine/'+n:src.read(n) for n in src.namelist()}
    files=orig.copy()
    voice=orig['engine/voice20.py'].decode()
    voice=replace(voice,('class Player(voice15.Player):','class Player(voice15.Player):\n'+PROJECT),
        ('        super().__init__(*args,**kw)',"        self.project09=kw.pop('project09',None)\n        super().__init__(*args,**kw)"))
    files['engine/voice20.py']=voice.encode()
    files.update({'parts/'+k:v for k,v in portable().items()})
    files['replay09.py']=RUNNER.encode()
    files['README.md']=guide.encode()
    files['references.json']=encode(references())
    files['credits/keyboard.md']=(MR09/'context/keyboard/README.md').read_bytes()
    files['credits/rules-fit.json']=(MR09/'rules-fit.json').read_bytes()
    for p in sorted((MR09/'books').glob('*/README.md')):
        files['credits/'+p.parent.name+'.md']=p.read_bytes()
    files['credits/couperin.md']=(MR07/'marks/README.md').read_bytes()
    srcnames=['close_policy.py','close_balance.py','passaggi.py','closing_roles.py','clausula_live.py']
    manifest=dict(mr06_archive=digest(previous.read_bytes()),modified=['engine/voice20.py'],
                  original_voice20=digest(orig['engine/voice20.py']),
                  sources={n:digest((HERE/n).read_bytes()) for n in srcnames},
                  files={n:digest(data) for n,data in sorted(files.items())})
    assert [n for n in orig if files[n]!=orig[n]]==manifest['modified']
    files['manifest.json']=encode(manifest)
    return files


def archive(folder,files):
    with zipfile.ZipFile(folder/ZIP,'x') as z:
        for name,data in sorted(files.items()):
            assert not Path(name).is_absolute() and '..' not in Path(name).parts
            item=zipfile.ZipInfo(name,date_time=(2026,12,22,0,0,0))
            item.external_attr=0o644<<16
            z.writestr(item,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)


def verify(folder):
    package=folder/'unpacked'
    caller=folder/'other-cwd'
    caller.mkdir()
    with zipfile.ZipFile(folder/ZIP) as z:
        assert not z.testzip()
        z.extractall(package)
    result=subprocess.run([sys.executable,'-IB',str(package/'replay09.py')],
                          text=True,cwd=caller,stdout=subprocess.PIPE,check=True,
                          env=dict(os.environ,MR09_VERIFY_TREE=str(ROOT)))
    log=json.loads(result.stdout)
    log.update(archive=ZIP,sha256=digest((folder/ZIP).read_bytes()))
    assert log['success'] and log['comparisons']==18
    assert not list(caller.iterdir())
    test_export=[sys.executable,'-IB',str(package/'replay09.py'),'--exercise','51c',
                 '--midi','take.mid','--performance','take.json']
    proc=subprocess.run(test_export,cwd=caller,stdout=subprocess.PIPE,check=True)
    receipt=json.loads(proc.stdout)
    assert receipt==read(caller/'take.json')['mr09']==log['cases']['51c']['cadence']
    assert digest((caller/'take.mid').read_bytes())==receipt['midi']
    assert 'FileExistsError' in subprocess.run(test_export,cwd=caller,text=True,
                                             capture_output=True).stderr
    assert digest((caller/'take.mid').read_bytes())==receipt['midi']
    moved=folder/'portable only'
    shutil.copytree(package/'parts',moved)
    lightweight='''import sys
sys.path.insert(0,sys.argv[1])
import mr09 as m
assert m.candidates(71,-1,2.4)
assert m._weights()['weights']
assert 'voice20' not in sys.modules
'''
    probe=[sys.executable,'-IB','-c',lightweight,str(moved)]
    subprocess.run(probe,cwd=caller,check=True)
    for name in ['rules09.json','balance07.json']:
        src=moved/name
        blob=src.read_bytes()
        src.write_bytes(blob+b' ')
        err=subprocess.run(probe,cwd=caller,capture_output=True,text=True)
        assert err.returncode!=0 and 'MR09 model mismatch: '+name in err.stderr
        src.write_bytes(blob)
    log.update(isolated=True,moved_policy=True,tampered_models_rejected=True,
               export_51c=True,no_overwrite=True)
    (folder/'replay.json').write_bytes(encode(log))
    return log


GUIDE = r'''# MR09 · Live cadences for a fixed continuo plan

The portable integration consists of **parts/mr09.py**, **parts/rules09.json** and **parts/balance07.json**. Copy the three files together into a private player and keep the credits. No training scripts, checkout paths, PDF scans, audio assets or process settings are required by the module. It resolves both files beside its source, checks their SHA-256 digests at first use and caches them. Tested with Python 3.14.7 and NumPy 2.4.2. Keep Python assertions enabled.

**Scope.** This is the automatic policy behind the live Schulenberg performances. The arranged D minor study, its written continuation after the arrival, the four-beat comparison and the general passagework layer are separate studies. The policy preserves the host's figures, planned thirds, voice ranks and destination. The six source performances used the default MR07 context setting with zero third changes. No rule here changes a major or minor third or detects a soloist.

## Integration in a copied player

Use the host's actual modules. The example assumes the same interfaces as the private MR06 worker. An engine with a moving reading path needs a new integration test. Keep the original path available for unsupported requests.

~~~python
import mr09
import cadence9, poly10, priority_runtime, grips04, grace_clock, grace_runtime, adapter

host = mr09.Engine(cadence9, poly10, priority_runtime, grips04,
                   grace_clock, grace_runtime, adapter)

def projected(player, i, events, quiet):
    proposal = mr09.apply(player, i, events, engine=host,
                          genre=priority_runtime.style, mode='cadence')
    return grips04.choose(player, i, proposal, quiet)
~~~

Call this once **after** the ordinary projection and **before** grips04.choose or keybed commit. The example includes choose already. In an R014-style MR06 worker, insert only the apply call between the existing projection and the existing choose call. Do not stack another MR07 offer, MR08 retiming pass or second grip selection on the same contact. If a host already provides the identical MR07 contact, retain one producer of that contact and use the complete adapter in its place.

* The arguments are the current Player, integer slot index, six-field projected contact tuples, the supplied host modules and the explicit MR06 genre. Each tuple holds start tick, end tick, MIDI key, hand, tag and protection flag. The call may update the current speculative log record and returns the proposed contacts. The existing keyboard still owns acceptance, retries and hearing. A cancelled trial must discard its log changes.
* Use mode='cadence' for the complete automatic policy, 'shake' for the MR07 control or 'off' to leave the projection untouched. No change to main's defaults is implicit. Conditions include a guarded fixed plan, the mixed continuo school and a harpsichord. Use the complete plan with its original pulse, adapter and MR04 gestures enabled. The worker rejects alternate right hands, organ settings, partial time slices and custom right-hand overrides. The module abstains on reading and organ paths or incompatible schools.
* The first stage uses the fitted chance of choosing the arrival side conditional on a mark, plus the original editorial limits and seeded draw. The second extends the last principal of a played approach shake only when the next rank and its fresh protected leading-tone resolution are known. It tries complete candidates by score, preserving the beginning of the shake. It retains the prior shake if none fit. A narrow ascending-sixth spelling exception is inherited for #3 resolving to a minor tonic. The clock, hands, held keys and long dissonance limit can eliminate routes.
* After commitment call `mr09.verify(piece, keyaudit.decode(assess10.encode(piece)))` to check the retained log against physical MIDI. It returns the joined slots, sources and actual contacts, including the destination attack. Also keep the host's own figure, coverage, fingering, keyboard, harmony and suspension validators. A failed whole-take check must reject the proposal or restart from the unchanged host path. The harness makes failures visible and does no seed search.
* `mr09.candidates(71, -1, 2.4)` returns complete cadence routes to B4, one staff step below at the start, in 2.4 seconds. `register=(48,84)` is the default. These are proposals under an ascending minor template, before checking the available fingers or harmony. The player filters the separate cadence layer to 42 examples, of which three need additional attacks beyond the structural arrival. The live player defers all three. The archived fitted file includes 23 other divisions for exact provenance. None is selected by this call. Score ratios come from transcriptions, and the host supplies tempo and the final sustain.

## Reproduce the comparisons

Extract **Continuo-MR09-Cadences.zip** in a new directory. The following commands can run from another working directory. Use absolute paths for the script as needed.

~~~sh
python -IB /path/to/replay09.py
python -IB /path/to/replay09.py --exercise 51c --midi new.mid --performance new.json
python -IB /path/to/replay09.py --exercise 312 --mode shake --midi earlier.mid
~~~

The first invocation checks the package manifest and runs 18 fresh processes, comparing all six exercises against frozen MIDI SHA-256 hashes in each mode. It also checks source IDs, the committed ticks and pitches of every new attack, abstentions and the 14 exact fourth-to-third suspensions in 5.1c. All paths use the same reference seeds and placement. In 3.6 the inherited MR06 fallback was already chosen, so both control and extension use placement='earlier'. Only 5.1c slots 3 and 40 and 3.12 slot 12 acquire extensions compared with MR07. The four others must match MR07 byte for byte. The MR06 control predates the entire additional cadence policy.

The optional Python entry is `replay09.perform(config, mode='cadence', placement='free', style='unspecified', midi=None, performance=None)`. See the exact argument sets under `cases[uid].job` in references.json. Output files must be new. Check the subprocess status before consuming any outputs. The entry returns a receipt, and the optional performance JSON includes the full player result and its mr09 receipt. MIDI receiver temperament and registration are external. This test covers the private archive and makes no claim of main-player replay, audio identity, historical accuracy or listener response to other scores.

The disposable reference engine starts from the frozen MR06 archive. Exactly one copied file differs, engine/voice20.py. It accepts a per-instance project09 callback through rh_options, applied to the parent's projected events. The new manifest records the original and new digests. The nested MR06 manifest records the prior archive. The example calls play.perform directly, without rebinding the projection method or the cadence planner. Use only replay09.py to run this example. Its isolated child runs inside engine because the older player expects that working directory and uses process-local MR06 placement and clock settings. The portable module changes neither the host's imports nor its working directory. Avoid importing the reference engine alongside another player.

## Attribution

Private noncommercial study. Preserve engine/SOURCES.md, engine/ACoRD-LICENSE.txt, engine/RUN-MR06.md, engine/PERIOD-CREDITS.json and the inherited ledgers. The prompts adapt David Schulenberg's [Figured Bass Practice](https://schulenbergmusic.org/figured-bass-practice/). The MR07 side weights adapt DCMLab's [Couperin concert material](https://doi.org/10.5281/zenodo.15027239) under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). See credits/couperin.md and the keyboard and performance credits in engine/SOURCES.md. Changes include score-derived features, fitted probabilities, transposition, keyboard filtering, automatic joins, a private callback and MIDI checks.

Source notes in credits cover Ganassi, Ortiz in two editions, Dalla Casa, Bovicelli, Rognoni and the context from C. P. E. Bach. They retain the original study references. Local links in those source notes point to the full study, which is separate. The model includes edition URLs, examples, one-based PDF pages and editorial assumptions. The package omits the scans and audio. Original materials retain their respective terms.
'''


def main():
    if not __debug__:raise RuntimeError('Use assertions')
    OUT.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        stage=Path(tmp)
        archive(stage,build(GUIDE))
        log=verify(stage)
        for name in ['parts','credits','README.md','manifest.json','references.json']:
            (stage/'unpacked'/name).rename(stage/name)
        outputs=['parts','credits','README.md','manifest.json','references.json',ZIP,'replay.json']
        if any((OUT/n).exists() for n in outputs):raise FileExistsError('Handoff already exists')
        for n in outputs:(stage/n).rename(OUT/n)
        print(log['sha256'],log['comparisons'])


if __name__=='__main__':main()
