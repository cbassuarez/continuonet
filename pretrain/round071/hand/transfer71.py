"""A separate panel using ordinary editor settings and seeds."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from batch71 import A,B,D2,UP,base,bars,batch,earlier
GROUPS=('ground','dance','key','lower','raised','organ','near','compound')
def cases(name):
    block=GROUPS.index(name)
    for seed in range(748000+100*block,748064+100*block):
        c=base(bars(A,B,'C3*2 Bb2',A,D2),1,seed)
        c.update(style='chaconne',florid=1)
        if name=='dance':c.update(style='passacaille')
        if name=='key':
            c.update(text=bars('D3*2 E3:6 | F3*2 D3','G3*2 E3:6 | A2*2 A2:#','D3*2 C3',
                               'D3*2 E3:6 | F3*2 D3','A2*2 F3 | Bb2:763*2 A2:85#3'),key='Dm',finish='D3*3')
        if name=='lower':c.update(text=c['text'].replace('85n3','853'))
        if name=='raised':c.update(text=bars(A,B,'C3*2 Bb2',UP,D2))
        if name=='organ':c.update(bpm=91,instrument='organ')
        if name=='near':c.update(text=bars(A,B,'C3*2 Bb2','C3*2 D3:6 | F3*2 C3',D2))
        if name=='compound':c.update(meter='6/8',style='sicilienne')
        yield str(seed),c
if __name__=='__main__':
    v=sys.argv[1]
    earlier.init(v)
    for name in sys.argv[2:]:batch(v,name,cases)
