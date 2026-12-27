"""Build a sealed R063 reader. Only the continuous upper-hand motor changes."""
from pathlib import Path
from hashlib import sha256
import json,sys,shutil,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round062/player-4ee006a8a26f.zip'
PIN='ae3ed565dea608f018dcd69e99add1f188f3263f384bbb588aeb40071280b807'
def pinned(f,h):
    b=f.read_bytes()
    assert sha256(b).hexdigest()==h
    return b
def stage(p):
    pinned(BASE,PIN)
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r062/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    dest=p/'r063'
    dest.mkdir()
    assert json.loads(pinned(D/'pace/results.json','0f52d9a11d5c4c312b5ca827f62ce0955e40338644f2661a310e99917607e108'))['choice']is None
    stats=json.loads(pinned(D/'pace/description.json','d641ed65d7a1e804459a83387e3f9e603033510f03a8587e5760e1af9d43cfc0'))['fit']['movingFast']['ms']
    cfg=dict(centerMs=stats['centerb'][2],iqrMs=stats['iqrb'][2])
    (dest/'pace63.json').write_text(json.dumps(cfg,indent=1)+'\n')
    shutil.copyfile(D/'sweep/motor63.py',dest/'motor63.py')
    shutil.copyfile(D/'sweep/landing63.py',dest/'landing63.py')
    reader=p/'reader.py'
    for a,b in [('ContinuoNet R062','ContinuoNet R063'),('def round062(','def round063('),
        ('round061 = round062','round061 = round062 = round063'),
        ('verified62 = verified61','verified63 = verified62 = verified61'),("model='R062'","model='R063'")]:
        edit(reader,a,b)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R062'","trace['model']!='R063'")
    edit(st,'untreated R062 reference','untreated R063 reference')
    free=p/'r059/free59.py'
    text=free.read_text()
    begin=text.index('# The trajectory can choose')
    end=text.index('@lru_cache(1)\ndef rates():')
    free.write_text(text[:begin]+'from r060.motion60 import interval as curve\nfrom r063.motor63 import run\n\n'+text[end:])
    flow=p/'r054/flow54.py'
    edit(flow,'from r062 import motion62','from r062 import motion62\nfrom r063.motor63 import clear_bass')
    edit(flow,'        if not grips04.feasible(p,i,bass+part):continue',
        '        if not clear_bass(p,i,part) or not grips04.feasible(p,i,bass+part):continue')
    edit(flow,'    gates=(1.92,1.37)',
        '''    # Carry a lighter release through the exit instead of suddenly
    # holding a wider grip over the voice that follows.
    gates=(1.37,1.92) if final and previous and previous['gate']==1.37 else (1.92,1.37)''')
    joins=p/'r062/motion62.py'
    edit(joins,'    import grips04','    import grips04\n    from r063.motor63 import clear_bass')
    edit(joins,'if trial and grips04.feasible','if trial and clear_bass(p,i,trial) and grips04.feasible')
    perf=p/'r054/perform54.py'
    edit(perf,'from . import flow54,ending54,closing54',
        'from . import flow54,ending54,closing54\nfrom r063 import landing63')
    edit(perf,'with flow54.plan(flow,last):',
        'with flow54.plan(flow,last),landing63.plan(base,flow,request):')
    voice=p/'voice11.py'
    edit(voice,'        mass=np.exp(base-base.max())*(w>=cuts)',
        '''        mass=np.exp(base-base.max())*(w>=cuts)
        from r063 import landing63
        retained=landing63.constrain(i,mass,choices,old,right)''')
    edit(voice,'        if len(possible)<2:return','        if len(possible)<2 and retained:return')
    edit(voice,'            if q==old:return','            if q==old and retained:return')
    edit(p/'play.py','        kb.commit(ending54.finish(kb.right,i,final_events,probe or omitted),i,end)',
        '''        from r063 import landing63
        shaped=ending54.finish(kb.right,i,final_events,probe or omitted)
        kb.commit(landing63.place(kb.right,i,shaped),i,end)''')
    edit(perf,'require(77<=min(gaps) and max(gaps)<=236 and all(m!=n or bridge and',
                '''require(min(gaps)>60 and max(gaps)<=236 and
                all(x+y>=146 for x,y in zip(gaps,gaps[1:])) and all(m!=n or bridge and''')
    note=p/'README.md'
    note.write_text('# R063 · Speed through a rolling passage\n\nOne reader for ordinary and requested figures. All earlier credits apply.\n\n'+note.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'063')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r063/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
