"""Check the exact diagnostic versus the alternate feel. Never used for fitting or selection."""
from pathlib import Path
from collections import Counter
from unittest.mock import patch
from hashlib import sha256
import sys,json
D=Path(__file__).resolve().parent;P=D.parent;ROOT=P.parent
L=ROOT/'local'/D.name
sys.path[:0]=[str(D),str(P/'round163')]
from capture163 import run
PIN='87834deebbb4c594e68d986945915528cfd8982c3e327090bcd638accd15e560'

def requests():
    raw=json.loads((ROOT/'local/round166/chaconne-8845.json').read_bytes())
    assert raw['info']['checkpoint']==PIN
    for c,r in zip(raw['jobs'],raw['replies']):
        assert not c.pop('silent',[])and not c.pop('hands',[])
        assert 0<=r['seed']-c['seed']<c.pop('tries')
        yield dict(c,seed=r['seed'],light=[],projection=None),r

def play(c):
    import reader,keyaudit,pulse9
    saved=pulse9.Player.shape; hits=[]
    def observe(*a,**kw):
        v=saved(*a,**kw);d=v[1]
        line=a[1]if len(a)>1 else kw['line']
        for t,w,f,step,shift in d.get('pairs',()):
            if not shift:continue
            tick=kw['base']+round(t*960)
            mid=kw['base']+round((t+w*f)*960)
            notes=[z[2]for z in line if t-1e-6<=z[0]<t+w-1e-6]
            if len(notes)==2:hits.append((tick,mid,tick+round(w*960),*notes,f))
        return v
    with patch.object(pulse9.Player,'shape',observe):
        p=reader.chains(**c)
    data=reader.verified24(p)
    ns,tempo,ppq=keyaudit.decode(data)
    assert ppq==960
    cut=c['continuation']['keep']
    end=round(960*p['bass'][cut][1])
    return p,[n for n in ns if n[0]<end],hits,tempo,sha256(data).hexdigest()

def hear(c):
    p,ns,offers,tempo,digest=play(c)
    attacks={(a,m)for a,u,m,h in ns if h==2}
    pairs=[]
    for a,b,end,m,n,f in sorted(set(offers)):
        if (a,m)in attacks and (b,n)in attacks:
            pairs.append(dict(kind='strand',a=a,b=b,end=end,plan=f,heard=(b-a)/(end-a)))
    d=[];wave=[]
    for j,(s,v)in enumerate(zip(p['structure'],p['voicelines'],strict=True)):
        if s['event']>=c['continuation']['keep']:continue
        if 'flow54'in v:wave.append(j)
        if 'dance119'in v:
            info=v['dance119']
            strikes=[t for m,a,lift,t,u in info['keys']if (t,m)in attacks]
            d.append(dict(slot=j,family=info['family'],strikes=strikes))
        time=v.get('timing')
        if not isinstance(time,dict)or not time.get('pairs')or 'keys'not in v:continue
        for pair in time['pairs']:
            if not isinstance(pair,dict)or not pair.get('unequal'):continue
            i=pair['i'];notes=v['keys'];xs=v['onsets']
            a,b=xs[i:i+2]
            end=xs[i+2]if i+2<len(xs)else round(960*(s['t']+s['d']))
            if (a,notes[i])in attacks and(b,notes[i+1])in attacks:
                pairs.append(dict(kind='division',a=a,b=b,end=end,plan=pair['fraction'],heard=(b-a)/(end-a)))
    return dict(sha=digest,tempo=tempo,count=len(ns),pairs=pairs,support=d,wave=wave)
def main():
    run.init('165')
    notes=[]
    for c,r in requests():
        data=hear(c)
        assert r['sha256']==data['sha']
        control=hear(dict(c,timing='micro'))
        notes.append(dict(seed=c['seed'],issued=data,control=control))
        print(c['seed'],len(data['pairs']),data['sha']==control['sha'],
              [round(x['heard'],3)for x in data['pairs']])
    (L/'reported.json').write_text(json.dumps(notes,indent=1)+'\n')
if __name__=='__main__':main()
