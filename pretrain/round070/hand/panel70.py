"""Exercise the unmodified primary reader and preserve observed hands, histories and choices."""
from pathlib import Path
import sys,json,gzip
from collections import Counter
from copy import deepcopy
from unittest.mock import patch
D=Path(__file__).resolve().parent;PRE=D.parents[1];L=PRE.parent/'local/round070/hand'
sys.path.insert(0,str(PRE/'round062'))
from motion import run as earlier
from motion.run import pan
from motion.audit import start,delta,clock
A='C3*2 D3:6 | Eb3*2 C3'
B='F3*2 D3:6 | G2*2 G2:#'
C='C3*2 Bb2 | Ab2*2 F2'
D2='G2*2 Eb3 | Ab2:763*2 G2:85n3'
UP='F2*2 G2:6 | Ab2*2 F2'
def bars(*parts):return ' | '.join(parts)
def base(text,passes,seed):
    return dict(key='Cm',meter='3/4',bpm=73,school='diruta',instrument='harpsichord',
                timing='micro',closing='key',seed=seed,passes=passes,text=text,finish='C3*3')
def jobs(name):
    pieces=[('eight',bars(A,B),2),('sixteen',bars(A,B,C,D2),2),
            ('shift',bars(A,B,'C3*2 Bb2',A,D2),1),('other',bars(A,B,UP,D2),1)]
    for k,(tag,text,passes)in enumerate(pieces):
        if name!=tag:continue
        for j in range(32):
            seed=7300000+1000*k+j
            yield str(seed),base(text,passes,seed)
def spec(v):
    return json.loads((PRE/('round'+v)/'candidate.json').read_bytes())
def path(v,name):
    return L/(spec(v)['source']+'-'+name+'.json.gz')
def stamp(v,name,jobs):
    return dict(archive=spec(v)['after_sha256'],cases=pan.fp(jobs),group=name,
                capture=pan.sha(Path(pan.__file__).read_bytes()),code=pan.sha(Path(__file__).read_bytes()))
def get(v,name,inputs=jobs):
    raw=json.loads(gzip.decompress(path(v,name).read_bytes()))
    assert raw['stamp']==stamp(v,name,list(inputs(name)))
    return raw['rows']
def capture(cfg):
    import reader
    # Record the outer invocation only. The original wraps all inner calls.
    heard=[]
    invoke=reader.chains
    def listen(*a,**kw):
        p=invoke(*a,**kw)
        heard.append(p)
        return p
    with patch.object(reader,'chains',listen):
        result=pan.capture(cfg)
    if 'error'in result:return result
    p=heard[-1]
    assert result['raw']==p['round024']['sha256']
    result['info']=[{k:r[k]for k in ('return70','action','type','family','subdivision','rank','keys','rhythm_forecast')
            if k in r}for r in p['voicelines']]
    result['hand']=p['round024'].get('join29',{}).get('after')
    return result
def hits(r):
    return {i:v['return70']for i,v in enumerate(r.get('info',[]))if 'return70'in v}
def collect(v,name,inputs=jobs):
    counts=Counter();data=[]
    panel=list(inputs(name));assert panel
    for tag,cfg in panel:
        row=capture(cfg)
        counts['calls']+=1
        counts['refusal']+=int('error'in row)
        counts['issues']+=int(bool(row.get('issues')))
        moments=hits(row)
        counts['uses']+=len(moments)
        counts['returns']+=bool(moments)
        if 'error'in row:print(tag,row['reason'][:95],flush=True)
        if counts['calls']%8==0:print(name,v,counts,flush=True)
        data.append(row)
    earlier.write(path(v,name),dict(stamp=stamp(v,name,panel),rows=data))
if __name__=='__main__':
    v=sys.argv[1];earlier.init(v)
    for name in sys.argv[2:]:collect(v,name)
