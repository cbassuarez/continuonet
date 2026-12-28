"""Use the exact registered harpsichord ranks and the full clock of the ordinary reading."""
from pathlib import Path
from collections import Counter
import sys,json
D=Path(__file__).resolve().parent
P=D.parent
L=P.parent/'local'
sys.path[:0]=[str(D),str(P/'round089')]
from listen160 import pin,fetch,source,verify,run,read,digest
from takes89 import reading
def get(v):
    return L/f'round{v}/voiced.json'
def capture(v):
    allcases=read(v,'first')
    cert=run.init(v)
    import reader,record
    cases={}
    for n,c in source():
        if not allcases[n]['windows']:continue
        p=reader.chains(**c)
        assert verify(p,c)['midi']==allcases[n]['midi']
        sec=record.clock(p)[1]
        t=reading(p)
        ns=[(r,round(x['on']*960),round(x['end']*960),x['hand'])for x,r in zip(p['actions'],t['notes'],strict=True)]
        assert len(ns)==len(t['notes'])
        cases[n]=dict(notes=ns,slots={i:(sec(x['t']),sec(x['t']+x['d']))for i,x in enumerate(p['structure'])})
        if len(cases)%24==0:print(v,len(cases),flush=True)
    obj=dict(archive=cert['after_sha256'],inputs=digest(source()),cases=cases)
    get(v).write_text(json.dumps(obj,separators=(',',':'))+'\n')
def records(v):
    obj=json.loads(get(v).read_bytes())
    assert obj['inputs']==digest(source())and obj['archive']==pin(v)
    return obj['cases']

def stimuli(a,b,target):
    rows={};notes=Counter()
    for name,x in a.items():
        y=b[name]
        assert x['slots']==y['slots']
        def ordered(n):return sorted(n['notes'],key=lambda p:(p[1],p[0][0],p[3]))
        for (u,t,end,h),(v,at,last,g)in zip(ordered(x),ordered(y),strict=True):
            assert t==at and h==g and u[:2]+u[3:]==v[:2]+v[3:]
            assert end==last and u==v or h=='R'and end<last and u[2]<v[2]
            notes['earlier']+=end!=last
        for r in target[name]['slots']:
            f=r['flow']
            if not f.get('ring160'):continue
            i=r['i']
            s,e=x['slots'][str(i)]
            def take(z):
                # Include the preceding resonance, the exact clock and registration.
                return [m+[h]for m,t,end,h in z['notes'] if m[1]<e and m[2]>s-2.5]
            changes=[]
            for j,u,w in f['ring160']:
                k=f['times'][j-2]
                m=f['pitches'][j-2]
                one,=[z for z,t,off,h in x['notes']if t==k and off==u and z[0]==m]
                two,=[z for z,t,off,h in y['notes']if t==k and off==w and z[0]==m]
                changes.append([m,one[2],two[2]])
                notes['changed']+=1
            rows[f'{name}/{i}']=dict(s=s,e=e,mode=f['mode'],roles=r['roles'],bass=r['bass'],
                           before=take(x),after=take(y),changes=changes)
    assert notes['earlier']==notes['changed']
    print(notes,len(rows))
    return rows
def assemble(v):
    a,b=records('158'),records(v)
    return stimuli(a,b,fetch(v,'on'))
def save(v,rows,arm='first'):
    path=L/f'round{v}/room-{arm}.json'
    obj=dict(archive=pin(v),stimuli=digest(rows),rows=rows)
    path.write_text(json.dumps(obj,separators=(',',':'))+'\n')
if __name__=='__main__':
    v=sys.argv[1]
    if '--pack'in sys.argv:save(v,assemble(v))
    else:capture(v)
