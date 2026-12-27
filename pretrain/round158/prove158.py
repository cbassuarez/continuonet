"""Rehearse a failed trial and inject corrupt accounts of the moving part."""
from collections import Counter
from copy import deepcopy
from unittest.mock import patch
from pathlib import Path
import sys,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from takes158 import read,run,LISTEN,samples,verify

def main():
    run.init('158')
    import reader,keyaudit
    from r069 import brush69
    from r155 import move155 as mv
    from r064 import guide64
    from r062 import motion62
    from r157 import octave157 as wide
    from r054 import flow54
    a,b=(read(v,'first')for v in ('152','158'))
    cases={n:c for n,c,m in samples('first')}
    counter=Counter()
    def negative(label,func,*args):
        try:func(*args)
        except ValueError:counter[label]+=1
        else:raise AssertionError(label)
    for label,n,_ in LISTEN:
        c=cases[n]
        p=reader.chains(**c)
        assert verify(p,c)['midi']==b[n]['midi']
        notes,tempo,_=keyaudit.decode(reader.verified54(p))
        time=keyaudit.clock(tempo)
        earlier=measured=None
        for i,f in mv.parts(p).items():
            if f['from_pitch']is None:earlier=[];measured=[];repeats=set()
            s=p['structure'][i]
            j=s['event']
            lo,hi=round(s['t']*960),round((s['t']+s['d'])*960)
            group=list(zip(f['times'],f['pitches'],strict=True))+list(map(tuple,f['extra62']))
            brush69.verify(p['seed'],j,f,earlier,notes,round(time(lo+1)-time(lo)),lo,hi,repeats)
            old=deepcopy(measured)
            leads=motion62.check(f,group,measured)
            if f.get('move155'):
                for name in ('attempt','spans','guide','pattern','rank','tail','pitch'):
                    q=deepcopy(f)
                    if name=='attempt':q['move155']['try155']=5
                    elif name=='spans':q['move155']['answers'].pop()
                    elif name=='guide':q['guide64'][0]+=1
                    elif name=='pattern':q['cycle'][0]=q['cycle'][1]
                    elif name=='rank':q['ranks']='?'+q['ranks'][1:]
                    elif name=='tail':q['tail64'][-1]+=1
                    elif name=='pitch':q['pitches'][6]+=1
                    negative(name,guide64.verify,p['seed'],j,q,earlier)
                negative('chord',motion62.check,f,group+[group[2]],old)
                counter['moves']+=1
            earlier+=leads
        with patch.object(mv,'preserve',side_effect=ValueError('proof'))as decline:
            q=reader.chains(**c)
        assert not mv._moving.get()
        assert verify(q,c)['midi']==a[n]['midi']
        assert decline.called==(label!='wave')
        counter.update(control=int(label=='wave'),restored=int(decline.called),attempted=decline.call_count)
    for mode in mv.MODES:
        for h in (3,5,7,9):
            keys=[60,60+h,72]
            zz=list(flow54.candidates(keys,mode))[-1]
            guide=list((zz*22)[:53])
            for seed in range(24):
                seq,marks=mv.propose(guide,[],list(range(len(guide))),[],[],seed,1,mode,0)
                assert wide.safe(guide,seq)
                if mode=='arc':
                    assert Counter(seq)==Counter(guide)and all(a%12==t%12 for a,t in zip(seq,guide))
                assert seq[:6]==guide[:6]and seq[-6:]==guide[-6:]
                counter.update(wide=1)
                counter[mode]+=int(bool(marks))
    assert counter['wide']==288 and all(counter[k]for k in mv.MODES)
    print(counter)
    path=D/'negative.json'
    if '--write'in sys.argv:path.write_text(json.dumps(counter,indent=1,sort_keys=True)+'\n')
    assert json.loads(path.read_bytes())==counter

if __name__=='__main__':main()
