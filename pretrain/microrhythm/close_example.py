"""A controlled four-way hearing of one close within a longer D-minor bass."""
from pathlib import Path
import json,sys
import numpy as np
from schulenberg import ROOT,item,study,organize,notes,Q,assess10,keyaudit,figcheck,sonority9,rendered,store,save,record,r
from plates import fingers,gc,MODEL,seed
from schulenberg import adapter

OUT=ROOT/'local/rhythm/micro-07'
BASS=('D3:53*3 | C3:6*3 | A2:5#3*3 | D3 E3:6 F3:53 | '
      'Bb2:53*3 | G2:53*3 | A2:5#3*3 | D3*3 | '
      'Bb2:53*3 | F3:53*3 | G2:53*3 | A2:5#3*3 | D3:53*3')
TEMPI=[86,90,85,91,91,91,88,85,81,76,88,89,86,81,76]


def music(third,side):
    p=study(BASS,'Dm',[3,4],86);p['meter']=3
    for j,bpm in enumerate(TEMPI):p['trajectory'][j]['mpb']=round(60.e6/bpm)
    clock,sec=record.clock(p)
    def q(m,a,b):item(p,m,a,b)
    def grip(t,l,u,z=.10):
        q(l,t,t+3-z);q(u,t+.045,t+3-z)
    def flourish(t,m,ps,d,pattern):
        unit=sec(t+1)-sec(t)
        ev=gc.contacts(pattern,ps,unit*d,seed(m),MODEL,adapter.model())
        for k,a,b in ev:q(k,t+a/unit,t+b/unit)
    grip(0,62,65)
    q(69,.105,1.46);q(70,1.51,1.94);q(69,2,2.5);q(67,2.535,2.92)
    q(64,3,5.9);q(69,3.045,5.32)
    flourish(3.10,'lean',[70,72],1.8,dict(quick=True));q(70,5,5.44);q(69,5.48,5.90)
    grip(6,64,69)
    q(73,6,7.88);q(74,8,8.45);q(73,8.5,8.91)
    for t,keys in [(9,(65,69,74)),(10,(64,67,72)),(11,(65,69,72))]:
        for k in keys:q(k,t,t+.894)
    grip(12,62,65)
    flourish(12.05,'upper',[70,72,70],1.82,{'speed':.62})
    q(69,14,14.47);q(70,14.51,14.89)
    q(62,15,17.9);q(67,15.045,16.865)
    q(70,15,16.45);q(69,16.49,16.93);q(67,17,17.46);q(70,17.51,17.9)
    # One fixed excursion in seconds. The upper line still approaches D by semitone.
    for t,lo,host,aux,name in [(18,64,73,74,'dominant'),(21,66 if third=='raised' else 65,74,76,'arrival')]:
        grip(t,lo,69)
        if side!=name:q(host,t,t+2.895)
        else:
            dt=sec(t+1)-sec(t)
            times=[0,.176,.306,.398,.492,.57,.661]
            for j,k in enumerate([host,aux]*3+[host]):
                q(k,t+times[j]/dt,t+(times[j+1]-.014)/dt if j<6 else t+2.895)
    grip(24,62,65)
    q(70,24.1,25.5);q(72,25.55,25.96);q(74,26,26.51);q(72,26.545,26.91)
    q(65,27,29.9);q(69,27.045,29.33)
    q(72,27,28.95);q(70,29,29.49);q(69,29.54,29.92)
    grip(30,62,67)
    flourish(30,'lower',[70,69,70,69,70],1.87,{'speed':.61})
    q(72,32,32.51);q(70,32.56,32.915)
    grip(33,64,69)
    q(73,33.02,34.93);q(74,35,35.43);q(73,35.5,36)
    q(65,36.115,38.75);q(69,36.063,38.75);q(74,36,38.81)
    organize(p)
    return p


def check(p,third,side):
    data=assess10.encode(p)
    ns,tm,q=keyaudit.decode(data)
    assert sorted(map(tuple,ns))==notes(p)
    literal=figcheck.check(p['expanded'],p['sig'],p['events'],.01)
    assert not literal['misses'] and literal['bass']['pitches_and_onsets_match'],literal['misses']
    # Unfigured third remains unfigured in the actual bass. Validate both effective readings.
    effective=BASS.replace('D3*3','D3:5#3*3' if third=='raised' else 'D3:53*3')
    report=sonority9.analyze(data,dict(p,expanded=effective))
    assert not report['alerts'] and not report['summary']['weak'],report['alerts']
    plan=fingers(data)
    assert any(a==21*q and m==(66 if third=='raised' else 65) for a,b,m,h in ns)
    assert all(m!= (65 if third=='raised' else 66) for a,b,m,h in ns if 21*q<=a<24*q)
    return data,dict(summary=report['summary'],assignments=plan['assignments'])


def main():
    versions=[];takes=[];audit={};audios=[]
    for third in ('raised','minor'):
        for side in ('dominant','arrival'):
            p=music(third,side)
            k=f'{third}-{side}'
            data,audit[k]=check(p,third,side)
            print(k,len(p['actions']),flush=True)
            versions.append((k,p,data))
    if '--render' not in sys.argv:return
    _,sec=record.clock(p)
    def at(q):return round(.13+sec(q),5)
    def common(p):return [n for n in notes(p) if not 18*Q<=n[0]<24*Q]
    for k,p,data in versions:
        assert common(p)==common(versions[0][1])
        assert record.clock(p)[0]==record.clock(versions[0][1])[0]
        audios.append(rendered(p,data))
    factor=10**(min(min(-19.8-l,-2.4-peak) for l,peak in (r.meter(x) for x in audios))/20)
    for (k,p,data),x in zip(versions,audios):
        (OUT/(k+'.mid')).write_bytes(data)
        info=audit[k]['audio']=store(OUT/k,x*factor,True)
        third,side=k.split('-')
        takes.append(dict(third=third,side=side,mp3=k+'.mp3',
           detail=('F♯ brightens the D chord.' if third=='raised' else 'F keeps the D chord in minor.')+' '+
             ('C♯ circles up to D before the bass arrives.' if side=='dominant' else 'D arrives on the beat, then reaches up to E.')))
    save(OUT/'close-audit.json',audit)
    save(OUT/'close.json',dict(title='Which note closes the phrase?',subtitle='D minor · 3/4 · Harpsichord',
         detail='The bass reaches D three times. It moves straight on the first time, rests at the second, then closes in minor. Change the middle cadence while the music plays.',
         seconds=info['seconds'],cues=[dict(label=l,start=at(a)-.10,end=at(b)-.10 if b<39 else info['seconds']) for l,a,b in
         [('Passing return',0,12),('Second phrase',12,24),('New departure',24,39)]],
         dominant=[at(18),at(21)],arrival=[at(21),at(24)],takes=takes))
    print(at(18),at(21),at(24),info)


if __name__=='__main__':main()
