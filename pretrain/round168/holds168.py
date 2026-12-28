"""Fresh explicit, prepared and registered controls in a sealed parent and its source overlay."""
from pathlib import Path
from collections import Counter
import json,sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from play168 import play,mount,L
from study168 import digest

# Plain third-degree bass does not occur anywhere in these controls.
# In C the B may still supply the leading-note shorthand.
EXERCISES=[
 ('seventh-c','Cm','C3*4 | F3*4 | Ab2:763*4 | G2:85n3*4'),
 ('seventh-d','Dm','D3*2 G2*2 | Bb2:763*4 | A2:85#3*4'),
 ('inside-g','Gm','G2*4 | C3*4 | Eb3:763*4 | D3:85#3*4 | G2*4 | D3:#3*4 | G2*4'),
 ('leading-c','C','C3*2 B2*2 | C3*4 | F2*4 | G2:4-3*4 | C3*4'),
 ('third-c','Cm','C3*4 | Eb3:6*4 | Ab2*4 | F3*4 | G2:#*4 | C3*4'),
 ('third-e','Em','E3*4 | G2:63*4 | A2*4 | B2:#3*4 | E2*4'),
 ('explicit-f','F','F3*4 | A2:5/3*4 | Bb2*4 | C3:4-3*4 | F2*4'),
 ('semis-c','C','C3*4 | E3:53*4 | F2*4 | G2*4 | C3*4'),
]

def controls(v,mode):
    spec,fn=mount(v,staged=mode=='staged')
    import reader,keyaudit,acoustics11,figcheck,substitution15
    from r029 import join29
    out=[]
    for i,(name,key,text) in enumerate(EXERCISES):
        for j in range(16):
            cfg=dict(text=text,key=key,meter='4/4',passes=1,
                instrument='harpsichord'if j%3 else 'organ',bpm=(72,86,102,64)[j%4],style='air',
                timing='micro',school='couperin',seed=1379100+i*16+j,florid=(1.,.5,1.,.75)[j//4],
                closing='key',tries=1)
            r,p=play(fn,cfg)
            if p is None:
                out.append(dict(name=name,requested=cfg['seed'],**r))
                continue
            assert cfg['seed']==r['seed']==p['seed']
            mi=keyaudit.decode(reader.verified24(p))
            assert keyaudit.scan(*mi)['passed']
            finger=p['fingering']['assignments']
            assert substitution15.verify(*mi,finger)
            fi=figcheck.check(p['expanded'],p['sig'],p['events'],.01)
            assert not fi['misses'] and fi['bass']['pitches_and_onsets_match']
            wanted=join29.sevenths(p,None)
            join29.complete(p,wanted,finger)
            assert list(map(bool,acoustics11.registered(p)))==[bool(n[3])for n in r['notes']]
            holds=[]
            for slot in p['structure'][1:]:
                tick=round(slot['t']*960)
                holds.extend((tick,n['pitch'],n['finger'],n['tick'],n['end']) for n in finger
                             if n['track']==2 and n['tick']<tick<n['end'])
            if i in (0,1):
                assert list(wanted)==[2]
                assert any(m%12==(7 if i==0 else 9)and t==round(p['structure'][3]['t']*960)for t,m,*_ in holds)
            if i in (4,5):assert p['structure'][1]['role']=='6'
            if i==4:assert p['structure'][4]['degrees'][3]==11
            s=p['structure'][1]
            out.append(dict(name=name,seed=r['seed'],midi=r['sha256'],raw=digest(r['notes']),
                role=s['role'],entry=s['voicing'],departure=p['structure'][-1]['voicing'],
                leadingSix=i==3 and any(m%12==7 for m in s['voicing']),
                checks=fi['hits'],writtenSeventh=len(wanted),rank=p['registration']['rank'],
                registered=sum(n[3] for n in r['notes']),hands=digest(finger),count=len(finger),holds=holds))
    (L/f'holds-{v}-{mode}.json').write_text(json.dumps(out,separators=(',',':')))
    ok=[d for d in out if 'midi'in d]
    print(mode,len(ok),Counter(d['name']for d in out if 'error'in d),
        Counter(d['rank']for d in ok),sum(len(d['holds'])for d in ok),
        sum(d['writtenSeventh']for d in ok),sum(d['leadingSix']for d in ok),
        sum(d['registered']for d in ok),sum(d['count']for d in ok))

if __name__=='__main__':controls(*sys.argv[1:])
