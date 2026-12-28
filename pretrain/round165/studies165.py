"""Regenerate the established native suites for a sealed reader, in separate interpreters."""
from pathlib import Path
import os,subprocess,sys
D=Path(__file__).resolve().parent
P=D.parent
L=P.parent/'local'
def invoke(s,version):
    tokens=s.replace('@',version).split()
    number,file=tokens.pop(0).split('/')
    filename=P/('round'+number)/(file+'.py')
    subprocess.run([sys.executable,'-IB',str(filename),*tokens],env={**os.environ,
        'VECLIB_MAXIMUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1'},check=True)
def programs():
    yield 'ordinary',['078/regression @','078/accepted @']
    yield 'sections',(['106/sections106 @ '+tag for tag in ('dev','fresh','draw','off')]+
        ['106/history106 @']+['113/capture113 @ '+tag+' full'for tag in ('selected','conditioned','levels','new')])
    yield 'streams',['121/returns121 @ '+arm for arm in ('with','without','replay')]
    yield 'hosts',['119/panel119 @ native','119/controls119 @','119/controls119 @ compare',
       '120/panel120 @','120/hands120 @','120/hands120 119 @']
    yield 'cross',['095/cross95 @']
    yield 'arrival',['143/retained143 @ '+name for name in ('transfer','later','further','guard','unseen')]
    yield 'material',['121/compare121 @','123/retry123 @','119/compare119 @']
if __name__=='__main__':
    v=sys.argv[1]
    assert v.isdigit()and (P/('round'+v)/'candidate.json').is_file()
    sets=dict(programs())
    for name in sys.argv[2:]or list(sets):
        for s in sets[name]:invoke(s,v)
