"""Fresh evaded exits and controls. Keep each actual exit hand when testing its return."""
from pathlib import Path
from collections import Counter
from copy import deepcopy
from hashlib import sha256
import gzip,json,sys
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent/'round129'))
from check129 import run,inspect,verify,BASE

PITCHES={'C':'C3 D3 E3 F3 G2 A2','Cm':'C3 D3 Eb3 F3 G2 Ab2',
         'D':'D3 E3 F#3 G3 A2 B2','Dm':'D3 E3 F3 G3 A2 Bb2',
         'G':'G2 A2 B2 C3 D3 E3','Gm':'G2 A2 Bb2 C3 D3 Eb3',
         'F':'F3 G3 A2 Bb2 C3 D3','Fm':'F3 G3 Ab2 Bb2 C3 Db3'}

def tests():
    for n,(key,notes)in enumerate(PITCHES.items()):
        t,s,m,d,v,a=notes.split()
        dom=v+(':#' if key.endswith('m')else '')
        for j in range(12):
            seed=671248+n*1549+129*j
            conf=dict(BASE,key=key,style='air',bpm=[54,76,105,64][j%4],meter='4/4'if j%2 else '3/4',
                      school=['continuo','diruta','couperin','santamaria'][(j+n)%4],
                      instrument='organ'if j%4==3 else 'harpsichord',florid=(.25,.5,.75,1.)[(j//2+n)%4])
            d0,d1=('2','2')if j%2 else ('1','2')
            lead=f'{t}*{d0} {m}:6*{d1} | {d}*{d0} {s}:6*{d1} | {s}*{d0} {dom}*{d1}'
            name=('evaded','step','tonic')[j//4]
            first=(a if name!='tonic'else t)
            then=(d+':6-5'if name=='evaded'else s+':6')
            head=f'{first}*{d0} {then}*{d1}'
            tail=f'{m}:6*{d0} {d}*{d1} | {dom}*{d0} {t}*{d1}'
            yield f'{name}-{key}-{j}',dict(conf,text=lead,finish=head,seed=seed,
                       continuation=dict(after=None,keep=6)),dict(conf,text=head+' | '+tail,seed=seed+513)

def capture(v):
    spec=run.init(v)
    import reader
    out={};failures=Counter()
    for name,a,b in tests():
        try:p=reader.chains(**a)
        except ValueError as err:out[name]=dict(prior=str(err)[-256:]);continue
        verify(p,a)
        after=p['round024']['join29']['after']
        c=dict(b,continuation=dict(after=after,keep=None))
        result=out[name]=inspect(c)
        if 'evaded'in result:
            assert not name.startswith('tonic')
            from r138 import evaded138
            piece=reader.chains(**c)
            state=after['body'];slot=piece['structure'][0]
            assert evaded138.promised(state,slot)==result['evaded']['motions']
            assert not evaded138.promised(dict(state,owed=[]),slot)
            assert not evaded138.promised(state,dict(slot,role='6'))
            prev=deepcopy(state)
            prev['physical']['rows'].clear()
            assert not evaded138.promised(prev,slot)
            failures['negative']+=3
    print(v,len(out),Counter('prior'if 'prior'in r else 'failed'if 'failed'in r else 'ok'for r in out.values()),failures)
    run.write(L/f'{v}-crossing.json.gz',dict(checkpoint=spec['checkpoint'],rows=out,
               inputs=sha256(json.dumps(list(tests())).encode()).hexdigest(),rejected=failures))
if __name__=='__main__':capture(sys.argv[1])
