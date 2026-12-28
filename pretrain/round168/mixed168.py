"""Put a literal correction in the same score as written motions and held notes."""
from pathlib import Path
from collections import Counter
import sys,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from play168 import mount,play,L
from study168 import digest

MIXED=[
 ('retained','Cm','C3*4 | Eb3*4 | F3*4 | Ab2:763*4 | G2:85n3*4'),
 ('twice','Dm','D3*3 | F3*3 | F3*3 | G2*3 | A2:4-#*3 | D3*3'),
 ('marked','Em','E2*3 | G2:6*3 | A2*3 | G2*3 | C3*3 | B2:#*3 | E3*3'),
 ('split','C','C3*4 | F3:5-6*4 | E3*4 | A2*4 | D3:6*4 | G2:4-3*4 | C3*4'),
]

def run(mode):
    spec,fn=mount('167',staged=mode=='staged')
    import reader,keyaudit,substitution15,figcheck,figures
    from r029 import join29
    out=[]
    for q,(name,key,text)in enumerate(MIXED):
        for i in range(8):
            cfg=dict(text=text,key=key,meter='3/4'if q in(1,2) else '4/4',passes=1,
                instrument='harpsichord',bpm=(80,100)[i%2],style='air',timing='micro',
                school='couperin',seed=1379300+q*8+i,florid=1.,closing='key',tries=1)
            r,p=play(fn,cfg)
            if p is None:
                out.append(dict(name=name,requested=cfg['seed'],**r))
                continue
            assert p['seed']==cfg['seed']==r['seed']
            mr=keyaudit.decode(reader.verified24(p));hand=p['fingering']['assignments']
            assert keyaudit.scan(*mr)['passed'] and substitution15.verify(*mr,hand)
            fi=figcheck.check(p['expanded'],p['sig'],p['events'],.01)
            assert not fi['misses']
            registered=join29.sevenths(p,None)
            join29.complete(p,registered,hand)
            if name=='retained':assert registered
            slots=p['structure']
            home=figures.keyinfo(key)[1]
            third=[s for s in slots if s['role']=='_' and (s['b']-home)%12 in (3,4)]
            bad=sum(any(m%12 not in s['pcs']for m in s['voicing'])for s in third)
            named=[s for s in slots if s['role']=='6']
            assert all(s['degrees'][6] in {m%12 for m in s['voicing']}for s in named)
            out.append(dict(name=name,seed=r['seed'],midi=r['sha256'],finger=digest(hand),
                contacts=len(hand),bad=bad,hits=fi['hits'],named=len(named),sevenths=len(registered)))
    file=L/f'mixed-{mode}.json'
    file.write_text(json.dumps(out,indent=1))
    y=[x for x in out if 'midi'in x]
    print(mode,len(y),Counter(d['name']for d in out if 'error'in d),sum(d['bad']for d in y),
        sum(d['hits']for d in y),sum(d['sevenths']for d in y),sum(d['named']for d in y))
    if mode=='staged':
        first=json.loads((L/'mixed-base.json').read_text())
        print('changed',[(a['name'],a.get('seed'),a.get('bad'),b.get('bad'))for a,b in zip(first,out)if a!=b])

if __name__=='__main__':run(sys.argv[1])
