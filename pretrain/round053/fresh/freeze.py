"""Choose bass designs and lock the matrix without importing the player."""
from pathlib import Path
from hashlib import sha256
from itertools import product
from fractions import Fraction
import json,re,runpy
D=Path(__file__).resolve().parent
PRE=D.parents[1]
old=runpy.run_path(str(PRE/'round038/transfer/freeze.py'))
extra=('038/transfer/panel','039/transfer/panel','040/transfer/panel','043/transfer/panel',
       '045/transfer/panel','046/challenge/panel','047/transfer/panel','048/transfer/panel',
       '049/transfer/panel','053/cadence/results')
designs=[
 ('Cm','V','4/4',71,'continuo','C3*2 G2 F2 | Eb3:6*2 D3:6 C3 | Ab2:763*2 G2:85n3*2','C3*4'),
 ('Cm','v','3/4',86,'couperin','C3 F3*2 | D3:6 Eb3 Bb2:6 | Ab2:763 G2:853*2',None),
 ('Gm','V','6/8',74,'diruta','G3*1.5 D3*1.5 | Bb2:6 C3*2 | A2:6*1.5 C3:6*1.5 | Eb3:763*1.5 D3:85#3*1.5',None),
 ('Em','v','2/4',89,'santamaria','E3 B2 | A2*2 | G2:6 F#2:6 | D3:6*2 | C3:763*2 | B2:853*2','E3*2'),
 ('Bm','V','3/4',79,'continuo','B2*2 D3:6 | F#3*1.5 E3*1.5 | A2 C#3:6*2 | G2:763*1.5 F#2:85#3*1.5','B2*3'),
 ('Am','v','4/4',95,'couperin','A2 C3 E3*2 | G2:6 B2:6*2 D3 | F3:763 E3:853*3',None),
 ('Dm','V','6/8',77,'diruta','D3*1.5 A2*1.5 | F3:6 C3:6 D3 | Bb2:6*1.5 A2:85#3*1.5',None),
 ('Am','V','4/4',83,'continuo','A2*2 E3 C3:6 | G2 B2:6 A2*2 | D3:853*2 E3:85#3*2','A2*4')]
def gather(obj):
    if isinstance(obj,str) and len(re.findall(r'(?<!\w)[A-G][#bn]?[1-5](?!\d)',obj))>1:
        yield old['shape'](obj)
    if isinstance(obj,(list,dict)):
        for val in (obj.values() if isinstance(obj,dict) else obj):yield from gather(val)
def lock(name,data):
    dest=D/name
    blob=(json.dumps(data,indent=1)+'\n').encode()
    if dest.exists():assert dest.read_bytes()==blob
    else:dest.write_bytes(blob)
    return sha256(blob).hexdigest()
def main():
    earlier=set()
    sources={}
    for k in old['OLDER']+extra:
        path=PRE/f'round{k}.json'
        if not path.exists():continue
        earlier.update(gather(json.loads(path.read_bytes())))
        sources[k]=old['digest'](path)
    panel=[]
    shapes=[]
    for i,(key,degree,meter,bpm,school,text,finish) in enumerate(designs):
        for bar in text.split('|')+([finish] if finish else []):
            assert sum(Fraction(w.split('*')[1]) if '*' in w else 1 for w in bar.split())==4*Fraction(meter)
        shape=old['shape'](text)
        assert shape not in earlier and shape not in shapes,(i,shape)
        shapes.append(shape)
        for instrument,seed in product(('harpsichord','organ'),(532317,532339)):
            cfg=dict(text=text,key=key,passes=2,meter=meter,bpm=bpm,school=school,
                     timing='micro',instrument=instrument,seed=seed)
            if finish:cfg.update(finish=finish)
            panel.append(dict(id=len(panel),design=i,quality=degree,slot=len(shape),
                 family='763' if i<6 else 'sixth' if i==6 else 'rising',cfg=cfg))
    pin=lock('panel.json',panel)
    lock('seal.json',dict(plan=old['digest'](D/'PLAN.md'),script=old['digest'](D/'freeze.py'),
         imported=old['digest'](PRE/'round038/transfer/freeze.py'),earlier=sources,
         earlier_vectors=len(earlier),vectors=shapes,panel=pin))
    print(pin,len(panel),len(sources),len(earlier))
if __name__=='__main__':main()
