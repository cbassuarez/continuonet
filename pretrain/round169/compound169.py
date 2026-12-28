"""Independent meter diagnostics. Do step pairs land across a pulse?"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from collections import Counter
from unittest.mock import patch
from diagnose169 import L,run,sha256,json
def case(seed,style='sicilienne',bpm=82,timing='inegal',key='G',bass='G2 E3 A2 C3 F#3:6 B2 C3 D3 G2',meter='6/8',pat=None,school='couperin',f=1):
    aa=bass.split()
    d=int(meter.split('/')[0])*4/int(meter.split('/')[1])
    durs=pat or [d]*len(aa)
    assert len(durs)==len(aa)
    text='';cur=0
    for b,h in zip(aa,durs):
        assert cur+h<d+.001
        text+=(' ' if cur else ' | ' if text else '')+b+'*'+(f'{h:g}')
        cur=(cur+h)%d
    assert cur==0
    return dict(key=key,text=text,meter=meter,school=school,passes=1,bpm=bpm,florid=f,seed=seed,
                instrument='harpsichord',timing=timing,closing='key',style=style)

def audit(c):
    import reader,keyaudit,pulse9,gait12
    from r110 import prefix110
    sig=tuple(map(int,c['meter'].split('/')))
    _,h=prefix110.size(sig)
    saved=pulse9.Player.shape; pairs=[]; moods=[]; vo=[]
    def observe(s,line,*a,**kw):
        v=saved(s,line,*a,**kw)
        d=v[1]
        for start,w,f,step,shift in d.get('pairs')or []:
            aa=kw['base']+round(start*960);bb=aa+round(w*f*960);z=aa+round(w*960)
            m=next(m for x,_,m in line if x==start+w/2)
            pairs.append(('strand',aa,bb,z,m,shift))
        return v
    with patch.object(pulse9.Player,'shape',observe):
        p=reader.chains(**c)
    data=reader.verified24(p);ns,tempo,ppq=keyaudit.decode(data)
    assert ppq==960
    ons={(t,m) for t,u,m,v in ns if v==2}
    for s,v in zip(p['structure'],p['voicelines']):
        timing=v.get('timing')or{}
        if isinstance(timing,dict)and timing.get('pairs')and v.get('keys'):
            for pair in timing['pairs']:
                if type(pair)!=dict or 'i'not in pair:continue
                k=pair['i']
                xs=v['onsets'];a=xs[k];b=xs[k+1];z=xs[k+2] if k+2<len(xs)else round((s['t']+s['d'])*960)
                # Set nominal spread start using the closing anchor.
                w=min((480,960),key=lambda w:abs(w-(z-a)))
                if abs(z-a-w)>w//3:continue
                pairs.append(('gait',z-w,b,z,v['keys'][k+1],pair['unequal']))
        if 'dance119'in v:moods.append((s['t'],v['dance119']['family']))
        if 'flow54'in v:vo.append(s['t'])
    hit=[(*r, (r[1]//h!=(r[3]-1)//h), (r[2]-r[1]-(r[3]-r[1])//2)) for r in pairs if (r[2],r[4])in ons]
    hit=sorted(set(hit))
    return dict(sha=sha256(data).hexdigest(),sig=sig,pairs=hit,n=len(ns),dances=moods,wave=vo,bpm=tempo[:1])
def jobs():
    for n in range(32):
        for i,(key,bass,pat)in enumerate((
            ('G','G2 E3 A2 C3 F#3:6 B2 C3 D3 G2',None),
            ('Dm','D3 F3 A2:# D3 C3 G2 Bb2 A2:# D3',None),
            ('C','C3 A2 F2 D3 B2:6 G2 E3:6 G2 C3',[3,1.5,1.5,3,1.5,1.5,1.5,1.5,3]))):
            yield case(1390000+3*n+i,bpm=[62,84,108,130][n%4],key=key,bass=bass,pat=pat)
def inspect(xs):
    print('all',len(xs),'ok',sum('sha'in x for c,x in xs))
    v=[(c,r)for c,x in xs for r in x.get('pairs',[])]
    print(Counter((r[0],r[3]-r[1],r[5],r[6])for c,r in v))
    print([(c['seed'],r)for c,r in v if r[6]][:9])
if __name__=='__main__':
    run.init('165')
    rs=[]
    for c in jobs():
        try:q=audit(c)
        except ValueError as exc:q=dict(error=str(exc))
        rs.append((c,q))
        if len(rs)%24==0:inspect(rs)
    (L/'compound.json').write_text(json.dumps(rs))
