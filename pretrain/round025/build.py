"""Seal one R025 archive from the known R024 release of the research reader."""
from pathlib import Path
from hashlib import sha256
import json
import sys
import shutil
import zipfile
import tempfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent))
from round023.build import hashes,fingerprint,edit

OUT=ROOT/'local/round025'
PARENT=ROOT/'local/round024/player-5ac06f1b0ab5.zip'
PIN='eb15073f70240e9854148bc2e1d12b3d3cf308281dba4bc39ab5de2baed9056b'
MODULES=('guard25.py','opening/touch25.py','opening/touch25.json','opening/execute25.py',
         'returns/returns25.py','returns/returns25.json','returns/echo25.py',
         'anticipate/anticipate25.py','dances/dance25.py','dances/dance25.json','bar25.py')


def stage(path):
    if sha256(PARENT.read_bytes()).hexdigest()!=PIN:
        raise ValueError('Unexpected R024 parent')
    with zipfile.ZipFile(PARENT) as z:
        files=json.loads(z.read('r024/manifest.json'))['files']
        z.extractall(path,sorted(files))
    if hashes(path)!=files:
        raise ValueError('Incorrect parent contents')
    for name in MODULES:
        target=path/'r025'/name
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(HERE/name,target)
    reader=path/'reader.py'
    edit(reader,'ContinuoNet R024','ContinuoNet R025')
    edit(reader,'def round024(','def round025(')
    edit(reader,'chains = continuo = round023 = round024','chains = continuo = round023 = round024 = round025')
    edit(reader,'verified23 = verified24','verified23 = verified25 = verified24')
    edit(reader,'from r024 import ledger24','''from r024 import ledger24
from r025 import bar25,guard25
from r025.returns import echo25
from r025.anticipate import anticipate25
from r025.opening import execute25''')
    edit(reader,'pince=None, **config','pince=None, opening=None, upper=None, anticipate=True, repeat=None, **config')
    edit(reader,'def round025(', '@guard25.paired(_LOCK,NoReading)\ndef round025(')
    edit(reader,"    with _LOCK, recall24.policy(**recall):",'''    if type(anticipate)!=bool:
        raise ValueError('Use a boolean for anticipation')
    if upper is not None and opening is not None:
        raise ValueError('Choose one new performance study')
    if upper is not None or opening is not None:
        if marked or recall or stroke is not None or pince is not None or request['mode'] not in ('cadence','reference'):
            raise ValueError('Keep performance studies independent')
    if opening is not None:
        opening=dict(opening)
    with _LOCK, recall24.policy(**recall), execute25.policy(opening), bar25.policy(upper), echo25.policy(repeat):''')
    edit(reader,'            p,packet = initial(packet,respond)','''            p,packet = initial(packet,respond)
            if anticipate:
                p=anticipate25.plan(p,packet,respond)''')
    edit(reader,"model='R024'","model='R025'")
    strokes=path/'r024/strokes/strokes24.py'
    edit(strokes,"trace['model']!='R024'","trace['model']!='R025'")
    edit(strokes,'untreated R024 reference','untreated R025 reference')
    edit(reader,"    result['evidence']=ledger24.evidence(p)",'''    if repeat is not None:
        result['echo25']=echo25.verify(p,repeat)
    if upper is not None:
        result['bar25']=bar25.verify(p,upper)
    if opening is not None:
        result['opening25']=execute25.verify(p,opening)
    result['evidence']=ledger24.evidence(p)''')
    edit(path/'play.py','    is_rare=(not omitted', '''    from r025 import bar25
    lead=bar25.lead(kb.right,i,events,quiet or probe or omitted)
    if lead is not None:
        kb.commit(lead,i,end)
        return
    is_rare=(not omitted''')
    edit(path/'play.py','        kb.commit(kb.right.project(i,events,quiet or probe,mode),i,end)',
        '''        from r025.opening import execute25
        from r025 import bar25
        projected=kb.right.project(i,events,quiet or probe,mode)
        projected=bar25.project(kb.right,i,projected,quiet or probe)
        kb.commit(execute25.respond(kb.right,i,projected,quiet or probe),i,end)''')
    edit(path/'voice20.py','        import priority_runtime as placement','''        from r025 import bar25
        z=bar25.adjust(self,i,head,z)
        from r025.returns import echo25
        z=echo25.adjust(self,i,head,z)
        import priority_runtime as placement''')
    edit(path/'play.py','        observed,v,feedback=kb.finish()', '''        from r025.opening import execute25
        execute25.listen(kb,env,k)
        observed,v,feedback=kb.finish()''')


def seal(stage,out,pin,version):
    out.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=out) as work:
        tmp=Path(work)
        player=tmp/'player'
        stage(player)
        files=hashes(player)
        identity=fingerprint(files)
        meta=dict(name='ContinuoNet R'+version,status='research',entry='reader.round'+version,
                  parent_zip=pin,sha256=identity,files=files)
        (player/('r'+version)/'manifest.json').write_text(json.dumps(meta,indent=2)+'\n')
        target=out/('player-'+identity[:12])
        contents=hashes(player)
        if not target.exists():
            player.rename(target)
        if hashes(target)!=contents:
            raise ValueError('Existing player modified')
        with zipfile.ZipFile(tmp/'player.zip','w') as archive:
            for k in contents:
                archive.writestr(zipfile.ZipInfo(k),(target/k).read_bytes(),zipfile.ZIP_DEFLATED)
        (tmp/'player.zip').replace(target.with_suffix('.zip'))
        return target


def build():
    return seal(stage,OUT,PIN,'025')


if __name__=='__main__':
    print(build())
