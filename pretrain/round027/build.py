"""Install one packed recurrence at the existing R026 protected return gate."""
from hashlib import sha256
import json,shutil,struct,sys,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent))
from round025.build import edit,hashes,seal

PIN='b8c1c3252a6f9bdb358cc9d0fa7d71028164336faf63970d33d15c05bb41d885'
PARENT=ROOT/'local/round026/player-536b00dd570f.zip'
SEQUENCE=HERE.parent/'round026/sequence'


def packed():
    source=(SEQUENCE/'weights.json').read_bytes()
    if sha256(source).hexdigest()!='e7e5ebb2aed356e14b0841463ae259066626d1798466b5ebb9348003c2b924a3':
        raise ValueError('Unexpected correction')
    arrays=json.loads(source)
    raw=b''.join(struct.pack('<d%db'%n,arrays[k]['scale'],*arrays[k]['q'])
                 for k,n in [('W',80),('G',80),('U',256),('v',16)])
    expected=json.loads((HERE/'precision/results.json').read_bytes())['models']['post8']
    if len(raw)!=464 or sha256(raw).hexdigest()!=expected['sha256']:
        raise ValueError('Mismatched numeric representation')
    return raw


def stage(player):
    if sha256(PARENT.read_bytes()).hexdigest()!=PIN:
        raise ValueError('Unrecognized R026 archive')
    with zipfile.ZipFile(PARENT) as z:
        files=json.loads(z.read('r026/manifest.json'))['files']
        z.extractall(player,sorted(files))
    if hashes(player)!=files:
        raise ValueError('R026 contents changed')
    target=player/'r027'
    target.mkdir()
    shutil.copyfile(HERE/'memory27.py',target/'memory27.py')
    track=(SEQUENCE/'track26.py').read_bytes()
    if sha256(track).hexdigest()!='6888547747d85f5645608f951d7b90611337f82aac78f0e175ad8ed8f5f32854':
        raise ValueError('Unexpected recurrent equation')
    (target/'track26.py').write_bytes(track)
    (target/'state.bin').write_bytes(packed())
    (target/'travel').mkdir()
    travel=HERE/'travel'
    confirmed=json.loads((travel/'confirmed.json').read_bytes())['files']
    for name in ('wait27.py','reassign.py'):
        body=(travel/name).read_bytes()
        if sha256(body).hexdigest()!=confirmed[name]:
            raise ValueError('Changed return preparation')
        (target/'travel'/name).write_bytes(body)
    reader=player/'reader.py'
    edit(reader,'ContinuoNet R026','ContinuoNet R027')
    edit(reader,'def round026(','def round027(')
    edit(reader,'round025 = round026','round025 = round026 = round027')
    edit(reader,'verified26 = verified25','verified27 = verified26 = verified25')
    edit(reader,"model='R026'","model='R027'")
    edit(reader,'anticipate=True, repeat=None, **config','anticipate=True, repeat=None, breath=False, **config')
    edit(reader,'    if type(anticipate)!=bool:',"""    if type(breath)!=bool:
        raise ValueError('Use a boolean for the return breath')
    if breath and (marked or not anticipate or any(x is not None for x in
            (study,remember,stroke,pince,opening,upper,repeat))):
        raise ValueError('Use the return breath on its own')
    if type(anticipate)!=bool:""")
    edit(reader,'                p=binds26.plan(p,packet,respond)',"""                p=binds26.plan(p,packet,respond)
                if breath:
                    from r027.travel import wait27
                    p=wait27.plan(p,packet,respond)""")
    strokes=player/'r024/strokes/strokes24.py'
    edit(strokes,"trace['model']!='R026'","trace['model']!='R027'")
    edit(strokes,'untreated R026 reference','untreated R027 reference')
    echo=player/'r025/returns/echo25.py'
    edit(echo,"    event,lag,hide=repeat.get",'''    if 'state' in repeat:
        from r027.memory27 import MODES
        if repeat['state'] not in MODES:
            raise ValueError('Unknown recurrent control')
    event,lag,hide=repeat.get''')
    edit(echo,"set(repeat)-{'event','lag','hide'}","set(repeat)-{'event','lag','hide','state'}")
    edit(echo,'    return dict(event=event,lag=lag,hide=hide)',"""    result=dict(event=event,lag=lag,hide=hide)
    if 'state' in repeat:
        result['state']=repeat['state']
    return result""")
    edit(echo,'        rows.append(_decision(i,vars(s),_meter(env.tag,env.meter),bass,attacks,lag,cfg))',
        """        meter=_meter(env.tag,env.meter)
        row=_decision(i,vars(s),meter,bass,attacks,lag,cfg)
        if 'state' in cfg:
            from r027.memory27 import apply
            apply(row,(vars(v) for v in env.sl[:i]),meter,bass,attacks,cfg)
        rows.append(row)""")
    edit(echo,'        if r!=check:',"""        if 'state' in cfg:
            from r027.memory27 import apply
            apply(check,p['structure'][:i],_meter(p,p['meter']),bass,attacks,cfg)
        if r!=check:""")
    edit(echo,'        if j not in result',"""        if 'state' in cfg:
            entry=result['rows'][-1]
            entry.update(state=cfg['state'],correction=r['state']['correction'],reset=r['state']['reset'])
            if cfg['state']!='full':
                entry['visible']=None
            if j-lag<=r['state']['reset']:
                entry['visible']=None
        if j not in result""")
    edit(echo,'        return dict(digest=sha256(data).hexdigest(),clock=(ppq,tempo),',"""        from r027.memory27 import protected
        return dict(digest=sha256(data).hexdigest(),clock=(ppq,tempo),
                    protected=protected(piece,notes,ppq) if 'state' in cfg else None,""")
    edit(echo,'    return dict(passed=all(checks.values()),checks=checks,changed=changed,',"""    if 'state' in cfg:
        checks['protected']=a['protected']==b['protected']
    return dict(passed=all(checks.values()),checks=checks,changed=changed,""")


def build():
    return seal(stage,ROOT/'local/round027',PIN,'027')


if __name__=='__main__':
    print(build())
