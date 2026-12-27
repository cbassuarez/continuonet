"""Build an isolated moving-grip checkpoint from the signed parent archive."""
from pathlib import Path
from hashlib import sha256
import json,sys,shutil,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round061/player-15f7a68cc400.zip'
PIN='0fdacacdd5dd59dce3ecfb170740304a12d92041d0d7689f362451d00bc5282a'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r061/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    dest=p/'r062'
    dest.mkdir()
    for src,h in [('written/law62.py','53b8ab0a19b69f61f1ee1b249a22475bbc1123cbf007ae0f8521446111d637af'),
               ('written/group62.json','c7c6f882f895bfea692f2d89be123ef118a30023f08f374a353d6cd16fe761d1')]:
        assert sha256((D/src).read_bytes()).hexdigest()==h
        shutil.copyfile(D/src,dest/Path(src).name)
    assert json.loads((D/'written/results.json').read_bytes())['transfer']=='history'
    shutil.copyfile(D/'motion/motion62.py',dest/'motion62.py')
    reader=p/'reader.py'
    for a,b in [('ContinuoNet R061','ContinuoNet R062'),('def round061(','def round062('),
        ('round060 = round061','round060 = round061 = round062'),
        ('verified61 = verified60','verified62 = verified61 = verified60'),("model='R061'","model='R062'")]:
        edit(reader,a,b)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R061'","trace['model']!='R062'")
    edit(st,'untreated R061 reference','untreated R062 reference')
    flow=p/'r054/flow54.py'
    edit(flow,'from r059 import free59','from r059 import free59\nfrom r062 import motion62')
    edit(flow,"[*wide,order]", "[*motion62.turns(keys,wide,e.seed,j,final),order]")
    edit(flow,"        ranks=''.join",'''        part,contacts=motion62.play(p,i,keys,bass,times,pitches,part,previous,outgoing)
        ranks=''.join''')
    edit(flow,'dict(**request,times=times','dict(**request,**contacts,times=times')
    perf=p/'r054/perform54.py'
    edit(perf,'        seq=[]\n        for v,s','        seq=[]\n        measured=[]\n        from r062 import motion62\n        for v,s')
    edit(perf,"            link=part.get('incoming')",'''            leads=motion62.check(part,actual,measured)
            if part['extra62']:
                times,keys=zip(*part['extra62'])
                check(dict(part,times=times,pitches=keys),s)
            link=part.get('incoming')''')
    edit(perf,"                next_at,next_pitch=actual[0]","                next_at,next_pitch=leads[0]")
    edit(perf,"            require(actual==list(zip(part['times'],part['pitches'])) and","            require(leads==list(zip(part['times'],part['pitches'])) and")
    edit(perf,'            seq.extend(actual)','            seq.extend(leads)')
    edit(perf,"        marks['roll']=dict(flow,seam=bridge,attacks=len(seq),","""        added=sum(len(v)-1 for v in measured)
        marks['roll']=dict(flow,seam=bridge,attacks=len(seq)+added,groups=len(seq),joined=added,""")
    note=p/'README.md'
    note.write_text('# R062 · Groups within moving passages\n\nOne reader for ordinary and requested figures. All earlier credits apply.\n\n'+note.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'062')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r062/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
