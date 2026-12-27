"""Locate audible closing gestures on the actual last chord. Demonstration cases only."""
from pathlib import Path
import sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'round120'))
from panel120 import report,run,verify
def seventh(quality,seed):
    sign='n'if quality=='V'else ''
    return dict(report,text=f'C3*2 F2:6*2 | Ab2:763*4 | G2:85{sign}3*4',key='Cm',seed=seed,
                bpm=68,closing='key',style='air',florid=1.)
def scan(v):
    spec=run.init(v)
    import reader,keyaudit
    from r029 import join29
    for seed in (71111,761052,772074,772056,*range(505820,505860)):
        for qual in ('V','v'):
            c=seventh(qual,seed)
            try:p=reader.chains(**c)
            except ValueError:continue
            verify(p,c)
            join29.complete(p,join29.sevenths(p,None),p['fingering']['assignments'])
            ns,tempo,_=keyaudit.decode(reader.verified24(p))
            keys=[(a-7680,m)for a,b,m,h in ns if h==2 and a>=7680]
            if len(keys)>2 or seed==71111:
                print(seed,qual,len(keys),p['voicelines'][-1].get('ending54',{}).get('mode'),keys,flush=True)
if __name__=='__main__':scan(sys.argv[1])
