"""Instrument an isolated copy of 7d2abf2. No edits in player/ or local/pretrain/."""
from pathlib import Path
from hashlib import sha256
import json
import shutil
import subprocess
import io
import tarfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RUN = ROOT/'local/rhythm/micro-01'
ENGINE = RUN/'engine'
COMMIT = '7d2abf2adb3534131c5907b61d48c13b4a021ca7'


def reference():
    """Use the same input even when another study advances the checkout."""
    dest = RUN/'reference'
    archive = subprocess.check_output(['git','archive',COMMIT,'player'],cwd=ROOT)
    dest.mkdir(exist_ok=True,parents=True)
    assert not dest.is_symlink() and not any(p.is_symlink() for p in dest.rglob('*'))
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        tar.extractall(dest, filter='data')
    return dest/'player'


def patch(name, changes):
    path = ENGINE/name
    assert not path.is_symlink()
    source = path.read_text()
    for old,new in changes:
        assert source.count(old)==1, (name,old)
        source=source.replace(old,new)
    path.write_text(source)


def build():
    src = reference()
    meta = json.loads((src/'checkpoint.json').read_text())
    for name,digest in meta['weights'].items():
        assert sha256((src/name).read_bytes()).hexdigest()==digest
    assert not ENGINE.is_symlink() and not any(p.is_symlink() for p in ENGINE.rglob('*'))
    shutil.copytree(src,ENGINE,dirs_exist_ok=True,ignore=shutil.ignore_patterns(
        '__pycache__','listening','*.mid','*.wav','*.mp3','*.flac','*.log'))
    for f in [HERE/'micro.py',HERE/'adapter.py',RUN/'timing.json']:
        shutil.copyfile(f,ENGINE/f.name)
    patch('gait12.py',[('if shift:center=_prior(position,w,bpm,meter,strong,pref,slope)',
        '''if shift:
            import adapter
            center=adapter.center(_prior(position,w,bpm,meter,strong,pref,slope),
                                  w,position,meter,bpm,keys[i:i+3])''')])
    patch('pulse9.py',[('center=ratio/(1+ratio)',
        '''import adapter
                path=[v[2] for v in line[index:index+3]]
                if index+2<len(line) and abs(line[index+2][0]-a-width)>.00001:path=[]
                center=adapter.center(ratio/(1+ratio),width,a,meter,bpm,path)''')])
    patch('voice14.py',[('                seq=[];ready={}',
        '''                import adapter
                ticks=adapter.branch(self,i,r,ps,ticks,len(on))
                seq=[];ready={}'''),
        ('prefix_gaps=[kb.sec(v-u)for u,v in zip(on,on[1:])]',
         "prefix_gaps=[kb.sec(v-u)for u,v in zip(branch['on'],branch['on'][1:len(on)])]")])
    patch('voice20.py',[('        return dict(fit,gaps=new,first=new[0],last=new[-1])',
        '''        import adapter
        if not self.writtenShape20 and len(new)==len(ps)-1:
            new=adapter.moving(new,ps,self,self.current20,4)
        return dict(fit,gaps=new,first=new[0],last=new[-1])''')])
    (ENGINE/'RUN-MR01.md').write_text((HERE/'INFERENCE.md').read_text())


if __name__=='__main__':
    build()
