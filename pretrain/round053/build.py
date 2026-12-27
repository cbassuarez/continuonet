"""Seal the internal player with portable clock observations and complete credits."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile,shutil
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent))
from round025.build import edit,hashes,seal
PIN='d55947013383656b8ec7a313bf415c9368e129406f836074bf081ef2af088cbf'
PARENT=ROOT/'local/round052/player-1b2a8b9c5ff3.zip'
WORK=ROOT/'local/round053'

def stage(player):
    if sha256(PARENT.read_bytes()).hexdigest()!=PIN:raise ValueError('Unrecognized R052')
    with zipfile.ZipFile(PARENT) as z:
        files=json.loads(z.read('r052/manifest.json'))['files']
        z.extractall(player,sorted(files))
    if hashes(player)!=files:raise ValueError('Parent failed verification')
    reader=player/'reader.py'
    edit(reader,'ContinuoNet R052','ContinuoNet R053')
    edit(reader,'def round052(','def round053(')
    edit(reader,'round051 = round052','round051 = round052 = round053')
    edit(reader,'verified52 = verified51','verified53 = verified52 = verified51')
    edit(reader,"model='R052'","model='R053'")
    stroke=player/'r024/strokes/strokes24.py'
    edit(stroke,"trace['model']!='R052'","trace['model']!='R053'")
    edit(stroke,'untreated R052 reference','untreated R053 reference')
    sys.path.insert(0,str(HERE))
    from ordering import integrate
    integrate(player,edit)
    (player/'r053').mkdir()
    shutil.copyfile(HERE/'time53.py',player/'r053/time53.py')
    shutil.copyfile(HERE.parent/'round025/dances/sources.json',player/'r053/editions.json')
    shutil.copyfile(HERE.parent/'round033/inventory.json',player/'r053/pulses.json')
    intro=player/'README.md'
    intro.write_bytes((HERE/'PLAYER.md').read_bytes()+intro.read_bytes())
    recurrent=player/'r027/memory27.py'
    edit(recurrent,'from math import log2','from r053.time53 import logtime,quarters')
    edit(recurrent,'flag-.5,*written[1:],log2(duration/',"flag-.5,quarters(s['d']),*written[2:],logtime(duration/")
    edit(player/'r042/memory42.py',"""    require(tuple(row['x'][1:4])==expected,'Observation disagrees with the written rhythm')""","""    # Earlier hands stored platform log2. Accept that value, including
    # its one-unit rounding neighborhood, or the portable value.
    from r053.time53 import quarters
    old=expected[0]
    measured=row['x'][1]
    require(tuple(row['x'][2:4])==expected[1:] and
            (measured==quarters(d) or abs(measured-old)<=math.ulp(old)),
            'Observation disagrees with the written rhythm')""")

def build():
    path=seal(stage,WORK,PIN,'053')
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
