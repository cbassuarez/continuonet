"""Make sure a brush is audible, came from the shared short gesture and can be refused."""
from pathlib import Path
from copy import deepcopy
import sys,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from panel69 import get,spec,pan,earlier
from check69 import clock,start,marks,detect

def inspect(row):
    from r059 import free59
    from r069 import brush69
    from r024.strokes import strokes24
    i,s,f=marks(row)[0]
    j=f['brush69']['index'];seed=int(row['arm']);event=s['event']
    a=start(s);b=a+round(s['d']*960)
    ms=clock(row)
    mpb=round(ms(a,a+1)*960000)
    prior=[(t,m)for r in row['lines'][:i]if (g:=r.get('flow54'))
           for t,m in zip(g['times'],g['pitches'],strict=True)]
    ns=pan.keys(row['rows'])
    def check(data,notes,seen):
        brush69.verify(seed,event,data,prior,notes,mpb,a,b,seen)
        assert len(seen)==2
    check(f,ns,set())
    adverse={}
    for name in ('on','off','pitch','missing','duplicate','late','earlier','history','repeat','zero'):
        v=deepcopy(f);notes=ns.copy();seen=set();mark=v['brush69']
        if name=='on':v['times'][j+1]+=1
        if name=='off':mark['release'][2]+=1
        if name=='earlier':mark['original'][1]=mark['original'][0]
        if name=='history':v['tail64'][-1]+=1
        if name=='pitch':v['pitches'][j+3]-=1
        if name=='repeat':seen.add(('previous',1))
        if name=='zero':mark['index']=0
        h=next(k for k,n in enumerate(notes)if n[3]==2 and n[0]==f['times'][j+4])
        if name=='missing':notes.pop(h)
        if name=='duplicate':notes.append(notes[h])
        if name=='late':
            t,u,m,hand=notes[h]
            notes[h]=t,u+1,m,hand
        try:check(v,notes,seen)
        except ValueError as err:adverse[name]=str(err)
        else:raise AssertionError(name)
    swipe,=detect(row)
    keys=f['pitches'][j:j+3]
    direct=strokes24._path(s,keys,'alternate',seed,event)
    assert direct==free59.brush(seed,event,keys)
    assert [int(n[0])for n in direct]==f['pitches'][j:j+9]
    # Preserve the *elapsed* enclosure while varying only tempo and tick units.
    times=f['times'][:j]+f['brush69']['before']+f['times'][j+9:]
    seq=f['pitches'][:j]+f['brush69']['original']+f['pitches'][j+9:]
    seconds=[]
    for bpm in [48,60,75,90,120,144]:
        rate=round(60000000/bpm)
        positions=[round((t-times[j])*mpb/rate)for t in times]
        result=brush69.fit(seed,event,j,positions,seq,rate)
        assert result is not None
        on,off,order=result
        assert order==f['pitches'][j:j+9]
        assert all(min(on[q+3]-u for u in off[q:q+3])*rate/960000>=50 for q in (0,3))
        seconds.append([round(t*rate/960000,4)for t in on+off])
    error=max(max(t)-min(t)for t in zip(*seconds,strict=True))
    assert error<3
    return dict(midi=row['raw'],pattern=swipe['pattern'],seed=seed,corruptions=adverse,
                elapsedMs=seconds,maxRangeMs=round(error,4))
def main():
    earlier.init('069')
    tests=[]
    for panel in ('ordinary','fresh','draw4'):
        tests.extend(inspect(r)for r in get('069',panel)if marks(r))
    assert {r['pattern']for r in tests}=={'rising','falling'}
    info=dict(archive=spec('069')['after_sha256'],bpms=[48,60,75,90,120,144],cases=tests)
    (D/'adverse.json').write_text(json.dumps(info,indent=1)+'\n')
    print(len(tests),max(v['maxRangeMs']for v in tests))
if __name__=='__main__':main()
