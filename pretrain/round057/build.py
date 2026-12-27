"""Isolate proposals from the weighting of physically equivalent rhythms."""
from pathlib import Path
from hashlib import sha256
import json,sys,shutil,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local/round057'
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
PIN='294b18a1a646025fd7e073ade3a3d4b6ec7d93b9ab074e089fef8684b23c5077'
BASE=L.parent/'round056/player-67eddc763680'
def stage(player,arm):
    archive=BASE.with_suffix('.zip')
    assert sha256(archive.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(archive) as z:
        files=json.loads(z.read('r056/manifest.json'))['files']
        z.extractall(player,sorted(files))
    assert hashes(player)==files
    reader=player/'reader.py'
    for before,after in [('ContinuoNet R056','ContinuoNet R057'),('def round056(','def round057('),
         ('round055 = round056','round055 = round056 = round057'),
         ('verified56 = verified55','verified57 = verified56 = verified55'),("model='R056'","model='R057'")]:
        edit(reader,before,after)
    stroke=player/'r024/strokes/strokes24.py'
    edit(stroke,"trace['model']!='R056'","trace['model']!='R057'")
    edit(stroke,'untreated R056 reference','untreated R057 reference')
    dest=player/'r057'
    dest.mkdir()
    shutil.copyfile(D/'choice57.py',dest/'choice57.py')
    voice=player/'voice12.py'
    if arm in ('windows','both'):
        edit(voice,'''            for width in widths:
                skip=s.d-width''','''            spans=[(q,s.d-q,False) for q in widths]
            if self.listener.compound and s.d>1.5:
                if abs((s.beat+s.d)/1.5-round((s.beat+s.d)/1.5))<1.e-7:
                    spans.append((1.5,s.d-1.5,False))
                if abs(s.beat/1.5-round(s.beat/1.5))<1.e-7:
                    spans.append((1.5,0.,True))
            for width,skip,opening in spans:''')
        edit(voice,'tuple(valid.items()),tempo,bind,','tuple(valid.items()),tempo,bind and not opening,')
        edit(voice,"                    ps=f['keys'];bound=f['bind']",
             """                    ps=f['keys'];bound=f['bind']
                    if opening and bound:continue""")
        edit(voice,'                    on=[0.]+[span-dur+u*dur/(tempo*width)',"""                    offset=0. if opening else span-dur
                    on=[0.]+[offset+u*dur/(tempo*width)""")
        edit(voice,'on=[0.]+[span-dur+sum(gaps[:j])','on=[0.]+[offset+sum(gaps[:j])')
        edit(voice,'reserve=reserve,span=span,weight=',"window57=('open' if opening else 'close' if self.listener.compound and width==1.5 and skip else None),reserve=reserve,span=span,weight=")
    if arm in ('balance','both'):
        edit(voice,'        idx=self.choose12(i,1,masses,X)','''        if L.compound and mode_depth and beat+self.listener.unit<=end:
            from r057 import choice57
            masses=choice57.adjust(self,masses,X,cands,probs)
        idx=self.choose12(i,1,masses,X)''')
    edit(voice,"        if self.perform_choice(i,cands[idx],proposed):return proposed","""        if self.perform_choice(i,cands[idx],proposed):
            info['pulse57']=dict(beat=beat,options=sorted({q['beat'][0] for q in cands}),
                                 window=cands[idx].get('window57'))
            return proposed""")
    f=player/'README.md'
    f.write_text('# R057 '+arm+'\n\nPrivate comparison only. Keep all R056 credits.\n\n'+f.read_text())
def main():
    result={'baseline':dict(player=str(BASE.relative_to(L.parent)),pin=PIN)}
    for name in ('windows','balance','both'):
        p=seal(lambda player:stage(player,name),L,PIN,'057')
        result[name]=dict(player=str(p.relative_to(L.parent)),pin=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    print(result)
    (D/'builds.json').write_text(json.dumps(result,indent=1)+'\n')
if __name__=='__main__':main()
