"""Teach only the execution of a fresh rising roll on the same ordinary hand."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile,shutil
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent))
from round025.build import edit,hashes,seal
PIN='051ab49748de66a527aaf1162e97aa9a14fb66d9aa38f7c69987c2abb67bf35c'
PARENT=ROOT/'local/round048/player-0a2d2d20a6ae.zip'
WORK=ROOT/'local/round049'
FIT=HERE.parent/'round048/roll/roll48.json'
LAW='f5661766d2402c6d77aff7ad3dcfdd698b982032496327a9cb47f2b9bcee998f'

def stage(player):
    if sha256(PARENT.read_bytes()).hexdigest()!=PIN:raise ValueError('Unrecognized R048')
    if sha256(FIT.read_bytes()).hexdigest()!=LAW:raise ValueError('Unrecognized timing distribution')
    with zipfile.ZipFile(PARENT) as z:
        files=json.loads(z.read('r048/manifest.json'))['files']
        z.extractall(player,sorted(files))
    if hashes(player)!=files:raise ValueError('Parent failed verification')
    reader=player/'reader.py'
    edit(reader,'ContinuoNet R048','ContinuoNet R049')
    edit(reader,'def round048(','def round049(')
    edit(reader,'round047 = round048','round047 = round048 = round049')
    edit(reader,'verified48 = verified47','verified49 = verified48 = verified47')
    edit(reader,"model='R048'","model='R049'")
    d=player/'r049'
    d.mkdir()
    shutil.copyfile(HERE/'rise49.py',d/'rise49.py')
    src=json.loads(FIT.read_bytes())
    fit={k:src[k] for k in ('format','n','atoms','license')}
    fit.update(sha256=LAW,source='ACoRD by Adam Štefunko, Suhit Chiruthapudi, Carlos Eduardo Cancino-Chacón and Jan Hajič jr. (2025), https://hdl.handle.net/11234/1-5963. Derived timing distribution, CC BY-NC-SA 4.0. See SOURCES.md and ACoRD-LICENSE.txt.')
    (d/'gaps49.json').write_text(json.dumps(fit,sort_keys=True)+'\n')
    stroke=player/'r024/strokes/strokes24.py'
    edit(stroke,"trace['model']!='R048'","trace['model']!='R049'")
    edit(stroke,'untreated R048 reference','untreated R049 reference')
    edit(stroke,"MODES = ('off'","from r049 import rise49\n\nMODES = rise49.MODES + ('off'")
    edit(stroke,'    if mode not in MODES:',"""    if mode in rise49.MODES and (not allowed or not check):
        raise ValueError('Request a fresh rise on an ordinary reading')
    if mode not in MODES:""")
    edit(stroke,'    path = _path(s, list(keys), mode)','')
    edit(stroke,'    latest = path[-1][1]',"""    path = (rise49.plan(q,s,fresh,mode,time,_need) if mode in rise49.MODES
            else _path(s,list(keys),mode))
    latest = path[-1][1]""")
    edit(stroke,"    change['future_refingered'] = _assign(p,q,keyaudit.decode(data),change['cut'])","""    change['future_refingered'] = (rise49.move(q,keyaudit.decode(data),change,_need)
        if mode in rise49.MODES else _assign(p,q,keyaudit.decode(data),change['cut']))""")
    edit(stroke,">= 30, 'indistinct attacks'",">= (8 if mode in rise49.MODES else 30), 'indistinct attacks'")
    edit(stroke,"    if mode.startswith('held_'):\n        _need(pitches","""    if mode in rise49.MODES:
        _need(pitches==expected,'rise changed key order')
        result.update(rise49.measured(p,mode,change,on,off,shifts,_need))
    elif mode.startswith('held_'):
        _need(pitches""")

if __name__=='__main__':print(seal(stage,WORK,PIN,'049'))
