"""Read the pinned five-D receipts. Stereo 100 ms RMS every 25 ms.

The default combines the two D registers coherently, in their own room
render before the shared full-mix gain. Also report their summed power.
"""
from hashlib import sha256
import json
from math import isfinite, log10
from pathlib import Path
import sys
import wave

sys.path.insert(0,str(Path(__file__).resolve().parent))
from portable_pedal import OUT, REFERENCE, OLD, SESSION, PIN, LEVELS, save

RATE=44100
HOP=.025
FLOOR=-55


def flags(low,d,f,a,db):
    peak=max(d,f,a)
    aboveLow=a>FLOOR and a>low+db
    aboveD=a>FLOOR and a>d+db
    return dict(AoverD3=aboveLow,
                AoverD3Only=aboveLow and not aboveD,
                AoverAllD=aboveD,
                AoverBoth=aboveD and a>f+db,
                Fweak=min(a,d)>FLOOR and f<min(a,d)-db,
                Dweak=min(a,f)>FLOOR and d<min(a,f)-db,
                Aweak=min(d,f)>FLOOR and a<min(d,f)-db,
                balanced=peak>FLOOR and min(a,d,f)>=peak-db,
                audibleBalance=min(a,d,f)>FLOOR and min(a,d,f)>=peak-db)


def metrics(frames,margin,bass):
    keys=flags(0,0,0,0,margin).keys()
    marks={k:[] for k in keys}
    for i,frame in enumerate(frames):
        for k,v in flags(*frame,margin).items():
            if v:
                marks[k].append(i)
    def spans(seq):
        segments=[]
        bars=[0]*5
        for i in seq:
            mid=(i+2)*HOP
            bars[sum(t<=mid for t in bass[:6])-1]+=1
            if segments and i==segments[-1][1]:
                segments[-1][1]+=1
            else:
                segments.append([i,i+1])
        longest=None
        if segments:
            start,end=max(segments,key=lambda pair:pair[1]-pair[0])
            longest=dict(begin=round((start+1.5)*HOP,5),end=round((end+1.5)*HOP,5),
                         seconds=round((end-start)*HOP,5))
        return dict(seconds=round(len(seq)*HOP,5),longest=longest,
                    byBar=[round(n*HOP,5) for n in bars])
    return {k:spans(v) for k,v in marks.items()}


def measured(split,roles,bass,notes,wav,folder):
    path=folder/wav['file']
    assert sha256(path.read_bytes()).hexdigest()==wav['sha256']
    with wave.open(str(path)) as w:
        assert w.getparams()[:3]==(2,2,RATE)
        assert sha256(w.readframes(w.getnframes())).hexdigest()==wav['pcmSHA256']
        assert abs(w.getnframes()/RATE-bass[5]-1.6)<.0001
    assert wav['contacts']==len(notes)
    null=max(p[k] for p in (split,roles) for k in ('preDb','gainProjectionDb','sharedDb'))
    assert null< -100 and split['delay']==roles['delay']
    keys=sorted(set(n[0] for n in notes))
    upper=keys[-1]==74
    assert keys==([50,65,69,74] if upper else [50,57,62,65])
    high,a=('D5','A4') if upper else ('D4','A3')
    power,coherent=[],[]
    for i,(s,g) in enumerate(zip(split['rows'],roles['rows'],strict=True)):
        assert s[0]==g[0] and abs(s[0]-i*HOP*RATE)<=.501
        row=dict(zip(split['columns'],s,strict=True))
        assert all(isfinite(x) for x in s+g)
        _,d,f,fifth=g
        for x,y in [(f,row['F4']),(fifth,row[a])]:
            if max(x,y)>-65:
                assert abs(x-y)<.05
        low=row['D3']
        summed=10*log10(10**(low/10)+10**(row[high]/10))
        coherent.append((low,d,f,fifth))
        power.append((low,summed,row['F4'],row[a]))
    assert 0<=HOP*len(coherent)+.1-bass[5]<HOP
    attacks={m:sum(n[0]==m for n in notes) for m in keys}
    upper=[n for n in notes if n[0]!=50]
    byBar=[sum(a<=n[1]<b for n in upper) for a,b in zip(bass,bass[1:6])]
    times=[0]+sorted(n[1] for n in upper)+[bass[5]]
    gaps=sorted(((b-a,a,b) for a,b in zip(times,times[1:])),reverse=True)
    return dict(file=wav['file'],sha256=wav['sha256'],seconds=bass[5],frames=len(coherent),
                nullDb=null,keys=attacks,upperByBar=byBar,upperContacts=len(upper),
                longestUpperAttackGap=[round(x,5) for x in gaps[0]],
                coherent={m:metrics(coherent,m,bass) for m in (9,12,15)},
                power12=metrics(power,12,bass))


def main():
    native=json.loads((OUT/'native.json').read_bytes())
    assert native['session']==SESSION and native['checkpoint']==PIN
    rows=[]
    historical=REFERENCE.parents[1]/'listen/65445'
    for level in LEVELS:
        label=f'pedal-{level}'
        filename=label+'.json'
        original=json.loads((REFERENCE/filename).read_bytes())
        together=json.loads((historical/filename).read_bytes())
        assert original['session']==together['session']==OLD
        assert original['notes']==together['notes'] and original['bass']==together['bass']
        assert together['probe']['columns']==['frame','D','F','A']
        expected=native['readings'][label]
        r=json.loads((OUT/filename).read_bytes())
        assert r['session']==SESSION and r['checkpoint']==PIN and r['reference']==OLD
        assert r['item']['cfg']==expected['config']==original['config']
        assert all(r['fresh']['bridge'][k]==v for k,v in expected['issued'].items())
        assert original['fresh']['bridge']['sha256']==expected['reference']
        assert r['fresh']['bass'][5]==expected['cut']
        assert r['fresh']['live'] and r['replay']['live']
        assert r['replay']['url']==r['fresh']['link']
        assert len(r['fresh']['notes'])==len(r['replay']['notes'])==len(r['replay']['strikes'])
        old=dict(split=original['probe'],roles=together['probe'],voices=original['voices'])
        cases={}
        for name,pair,bass,notes,folder in [
            ('R120archived',old,original['bass'],original['notes'],REFERENCE),
            ('R120sameRoom',r['previous'],original['bass'],original['notes'],OUT),
            ('R167',r['current'],r['fresh']['bass'],expected['opening'],OUT)]:
            m=measured(pair['split'],pair['roles'],bass,notes,pair['voices']['mix'],folder)
            cases[name]=m
            print(level,name,{k:v['seconds'] for k,v in m['coherent'][12].items()},
                  m['upperByBar'],m['longestUpperAttackGap'])
        rows.append(dict(level=level,play=r['fresh']['url'],saved=r['fresh']['link'],
                         contacts=len(r['fresh']['notes']),midi=expected['issued']['sha256'],
                         refMidi=expected['reference'],receipt=sha256((OUT/filename).read_bytes()).hexdigest(),
                         cases=cases))
    report=dict(session=SESSION,checkpoint=PIN,reference=OLD,gateDb=FLOOR,
                rate=RATE,hop=HOP,width=.1,rows=rows)
    print('room',save('room.json',report))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    main()
