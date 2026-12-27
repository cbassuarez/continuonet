"""Seal the internal player with portable clock observations and complete credits."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile,shutil
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent))
from round025.build import edit,hashes,seal
PIN='1f70325aa2844bea4b4118f4c3418005efbec15ba4f4ca049e28ad3e9b60d525'
PARENT=ROOT/'local/round053/player-6dcb41c88097.zip'
WORK=ROOT/'local/round054'

def stage(player):
    if sha256(PARENT.read_bytes()).hexdigest()!=PIN:raise ValueError('Unrecognized R053')
    with zipfile.ZipFile(PARENT) as z:
        files=json.loads(z.read('r053/manifest.json'))['files']
        z.extractall(player,sorted(files))
    if hashes(player)!=files:raise ValueError('Parent failed verification')
    reader=player/'reader.py'
    edit(reader,'ContinuoNet R053','ContinuoNet R054')
    edit(reader,'def round053(','def round054(')
    edit(reader,'round052 = round053','round052 = round053 = round054')
    edit(reader,'verified53 = verified52','verified54 = verified53 = verified52')
    edit(reader,"model='R053'","model='R054'")
    stroke=player/'r024/strokes/strokes24.py'
    edit(stroke,"trace['model']!='R053'","trace['model']!='R054'")
    edit(stroke,'untreated R053 reference','untreated R054 reference')
    (player/'r054').mkdir()
    for name in ('flow54','ending54','perform54','pattern54','change54','spread54','closing54','link54'):
        shutil.copyfile(HERE/(name+'.py'),player/'r054'/(name+'.py'))
    edit(reader,'@bass47.ordered(_LOCK)','@perform54.compose(_LOCK)\n@bass47.ordered(_LOCK)')
    edit(reader,'from r047 import bass47','from r054 import perform54\nfrom r047 import bass47')
    play=player/'play.py'
    edit(play,'    lead=music33.lead(kb.right,i,events,quiet or probe or omitted)',
         '    from r054 import flow54\n    lead=flow54.offer(kb.right,i,events,quiet or probe or omitted)\n    if lead is None:lead=music33.lead(kb.right,i,events,quiet or probe or omitted)')
    edit(play,'        kb.commit(return40.project(kb.right,i,projected),i,end)',
         '        from r054 import ending54,link54\n        final_events=link54.offer(kb.right,i,return40.project(kb.right,i,projected),probe or omitted)\n        kb.commit(ending54.finish(kb.right,i,final_events,probe or omitted),i,end)')
    for name in ('rhythm/rhythm54.json','rhythm/credits54.json','close/closing54.json','support/support54.py'):
        shutil.copyfile(HERE/name,player/'r054'/Path(name).name)
    join=player/'r029/join29.py'
    edit(join,'                if standalone and not rehearse:\n                    return first',
         '                from r054 import support54\n                if standalone and not rehearse:\n                    return support54.apply(first)')
    edit(join,"                    trace=p['round024']\n                    if rehearse:", """                    if whole and required:
                        supported=support54.apply(p)
                        if supported is not p:
                            try:
                                trial=judge(supported,continuation,state,projection)
                                if rehearse:
                                    newflags=rehearse43.compare(first,supported,required,pinned)
                                    require(not back44.lost(supported,wanted),'Lost marked motion')
                                    lead46.check(first,supported)
                            except (ValueError,AssertionError):
                                pass
                            else:
                                p,outcome=supported,trial
                                if rehearse:flags=newflags
                    trace=p['round024']
                    if rehearse:""")
    intro=player/'README.md'
    intro.write_bytes((HERE/'PLAYER.md').read_bytes()+intro.read_bytes())

def build():
    path=seal(stage,WORK,PIN,'054')
    import io,copy
    archive=path.with_suffix('.zip')
    compressed=io.BytesIO()
    original=archive.read_bytes()
    with zipfile.ZipFile(io.BytesIO(original)) as src,zipfile.ZipFile(compressed,'w') as dst:
        for item in src.infolist():
            dst.writestr(copy.copy(item),src.read(item),compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    with zipfile.ZipFile(io.BytesIO(original)) as before,zipfile.ZipFile(compressed) as after:
        assert before.namelist()==after.namelist()
        assert all(before.read(f)==after.read(f) for f in before.namelist())
    packed=compressed.getvalue()
    result=dict(before=len(original),before_sha256=sha256(original).hexdigest(),after=len(packed),
                after_sha256=sha256(packed).hexdigest(),parent=len(PARENT.read_bytes()),files=len(hashes(path)))
    (HERE/'compression.json').write_text(json.dumps(result,indent=1)+'\n')
    tmp=archive.with_suffix('.packing')
    tmp.write_bytes(packed)
    tmp.replace(archive)
    return path

if __name__=='__main__':print(build())
