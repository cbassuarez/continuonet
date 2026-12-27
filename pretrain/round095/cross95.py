"""Same-seed style controls over long statements. Capture the complete performance."""
from collections import Counter
import gzip,json,sys
from pathlib import Path
D=Path(__file__).resolve().parent
PRE=D.parent
L=PRE.parent/'local'/D.name
sys.path[:0]=[str(PRE/'round092'),str(PRE/'round090')]
from capture92 import measure,run,pan,sha
from inputs90 import TONES,STYLES
METERS=[('2/4',1,1),('3/4',2,1),('4/4',2,2),('6/8',1.5,1.5),('3/2',4,2),('12/8',3,3)]
def cases():
    for j,(key,(u,m,f,g,a,s,pc)) in enumerate(TONES.items()):
        for k,(meter,d,e)in enumerate(METERS):
            for r in range(6):
                i=(j*6+k)*6+r
                major=(j+k+r)%2==0
                organ=(j+3*k+r)%6==1
                def bar(x,y,h=d,t=e):return f'{x}*{h:g} {y}*{t:g}'
                close=bar(a+':63',g+':85'+(s if major else'')+'3')
                if r==5:close=bar(g,u)
                text=' | '.join([bar(u,f),bar(u,m+':6',e,d),bar(u,f,e,d),close])
                for b,style in enumerate(STYLES):
                    c=dict(text=text,key=key,seed=951000+i,style=style,meter=meter,
                        school=('couperin','continuo','couperin','diruta','couperin','santamaria')[r],
                        instrument='organ'if organ else'harpsichord',passes=1+(r%2),
                        bpm=[71,81,93,102,86,79][(j+k+r)%6],florid=1,closing='key',timing='micro')
                    if r in (2,3,4,5):c['finish']=f'{u}*{d+e:g}'
                    yield f'{i:03}-{b}',c
def design():
    return dict(panel=pan.fp(dict(cases())),source=sha(Path(__file__)),
        method=sha(PRE/'round092/capture92.py'),names=sha(PRE/'round090/inputs90.py'),plan=sha(D/'PLAN.md'))
def path(v):return L/(v+'-cross.json.gz')
def read(v):
    z=json.loads(gzip.decompress(path(v).read_bytes()))
    assert z['design']==design()
    assert z['player']==json.loads((PRE/('round'+v)/'candidate.json').read_bytes())['after_sha256']
    assert list(z['rows'])==list(dict(cases()))
    return z['rows']
def record(v):
    cfg=design()
    test=D/'cross.json'
    if not test.exists():test.write_text(json.dumps(cfg,indent=1)+'\n')
    assert json.loads(test.read_bytes())==cfg
    spec=run.init(v)
    import reader
    assert reader.chains is getattr(reader,'round'+v)
    out={};n=Counter()
    for j,(idx,c)in enumerate(cases()):
        sample=out[idx]=measure(c)
        n['jobs']+=1
        if 'refused'in sample:
            if not n['refused']:print(idx,sample,flush=True)
            n['refused']+=1
        for seg in sample.get('segments',()):
            n['short']+='small'in seg
            n['adjusted']+='room92'in seg
        if j%48==47:print(v,n,flush=True)
    run.write(path(v),dict(design=cfg,player=spec['after_sha256'],rows=out))
if __name__=='__main__':record(sys.argv[1])
