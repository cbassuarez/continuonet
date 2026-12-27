"""Build the single R066 reader from the sealed R065 parent and contact duration model."""
from pathlib import Path
from hashlib import sha256
import sys,shutil,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round065/player-e5aaee348365.zip'
PIN='cb44a1e53aea8948ed9580efa83a9f0b4a7b7307d4084f8eab04cf6e7676b2b3'
def pinned(f,h):
    b=f.read_bytes()
    assert sha256(b).hexdigest()==h
    return b

def stage(p):
    pinned(BASE,PIN)
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r065/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    dest=p/'r066'
    dest.mkdir()
    result=json.loads(pinned(D/'release/tests.json','8e4f4f955c2cf6b1031e6544e9e8a5a581e271c1de2dda500da606fdf6927562'))
    grip=result['tasks']['grip']['choice']
    assert grip['winner']=='geometry' and grip['decisions']['geometry-q']['passed']
    pinned(D/'release/ring66.json','5b89088b45b0f4ab385b323f9727109636d3092c99960ac3c22222d236e8e288')
    pins=json.loads((D/'release/trained.json').read_bytes())['pins']
    for f in ('ring66.py','groups.json'):pinned(D/'release'/f,pins[f])
    summary=json.loads((D/'release/groups.json').read_bytes())['widths']['24']['summary']
    ceiling=sorted(summary[f'{i}|wideSweep']['togetherMs'][1]for i in (1,2,3))[1]
    (dest/'duration66.json').write_text(json.dumps(dict(ceilingMs=ceiling))+'\n')
    for name in ('release/ring66.py','release/ring66.json','hand/hold66.py'):
        shutil.copyfile(D/name,dest/Path(name).name)
    reader=p/'reader.py'
    for a,b in [('ContinuoNet R065','ContinuoNet R066'),('def round065(','def round066('),
        ('round064 = round065','round064 = round065 = round066'),
        ('verified65 = verified64','verified66 = verified65 = verified64'),("model='R065'","model='R066'")]:
        edit(reader,a,b)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R065'","trace['model']!='R066'")
    edit(st,'untreated R065 reference','untreated R066 reference')
    flow=p/'r054/flow54.py'
    edit(flow,"        ranks=''.join", """        from r066 import hold66
        part,ring=hold66.play(p,i,bass,keys,times,pitches,part,contacts,request,incoming,contour['parts64'])
        ranks=''.join""")
    edit(flow,'**contour,times=times','**contour,ring66=ring,times=times')
    perf=p/'r054/perform54.py'
    edit(perf,"            guide64.verify(p['seed'],j,part,seq)", """            guide64.verify(p['seed'],j,part,seq)
            from r066 import hold66
            hold66.verify(p['seed'],j,part,ns,round(ms(a,a+1)*960000),a,b)
            grip=[(t,u,m,'R','',True)for t,u,m,h in ns if h==2 and a<=t<b]
            require(guide64.voices(grip,s['voicing'],a,b)==part['parts64'],'changed moving part')""")
    edit(perf,"if str(exc) in ('lost cadence',","if str(exc) in ('changed moving part','lost cadence',")
    edit(perf,'                            closer=entry65.reduce_grip(q,flow) or guide64.protect(q,flow)',
        """                            from r066 import hold66
                            closer=hold66.shorten(q,flow) or entry65.reduce_grip(q,flow) or guide64.protect(q,flow)""")
    note=p/'README.md'
    note.write_text('# R066 · Ringing into a grip\n\nOne reader and a signed-byte contact model. All earlier credits apply.\n\n'+note.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'066')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r066/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
