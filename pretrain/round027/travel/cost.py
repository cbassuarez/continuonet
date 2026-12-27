"""Isolate voice11's explicit recent-key penalty at a single decision."""
import copy
from contextlib import contextmanager
from unittest.mock import patch
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from observe import *

OPEN=(
   ('arc','C','2/4','C3 E3 | F3 D3 | B2:6 D3','G2*2 C3*2'),
   ('skip','G','2/4','G3 B3 | A3 F#3:6 | D3 A2','D3*2 G2*2'),
   ('step','Am','3/4','A2 B2 C3 | E3 D3 F3 | D3 C3 B2:6','E2:#*3 A2*3'),
   ('turn','F','3/4','F3 C3 G2 | Bb2*2 C3 | D3*2 G2','C3*3 F3*3'),
   ('dotted','D','6/8','D2*1.5 F#2:6*1.5 | G2*1.5 A2*1.5 | B2*1.5 E3*1.5','A2*3 D3*3'),
   ('south','Em','6/8','E3*1.5 B2*1.5 | A2*1.5 G2*1.5 | D3*1.5 F#2:6*1.5','B2:#*3 E3*3'),
)


def opened():
    for j,(name,key,meter,text,finish) in enumerate(OPEN):
        for k in range(4):
            yield dict(name=name,cfg=dict(text=text,key=key,meter=meter,finish=finish,passes=2,
                seed=27101+4*j+k,school='continuo',bpm=(90,104,76,110)[k],
                instrument=('organ','harpsichord')[(j+k)%2],florid=(0,.25,.5,0)[k],timing='micro'))


def clone(r):
    alt=copy.copy(r)
    alt.log=[*r.log[:-1],r.log[-1].copy()]
    alt.kb=copy.copy(r.kb)
    alt.kb.count=r.kb.count.copy()
    alt.env=copy.copy(r.env)
    for key in ('path','enter','leave','carry'):
        setattr(alt.env,key,copy.deepcopy(getattr(r.env,key)))
    return alt


@contextmanager
def hide_age(r):
    lines,seconds=r.context
    old=r.forecast
    def forecast(i,unused,seconds,mask):
        return old(i,lines,seconds,mask)
    altered=[]
    for line in lines:
        v=list(line)
        if len(v)>1:
            m,a,u=v[-1]
            v[-1]=(m,a,min(u,1-.100/seconds))
        altered.append(v)
    with patch.object(r,'context',(altered,seconds)),patch.object(r,'forecast',forecast):
        yield


@contextmanager
def inspect(mask=None):
    old=voice11.Player.prepare
    def paired(r,i,protect):
        e=r.env
        if (not r.context or r.due or not e.guarded or i+1>=len(e.sl) or not r.post
            or r.independent or e.carry[i] or getattr(r,'reading21',False)
            or getattr(e.sl[i],'terminal',False) or getattr(e.sl[i],'hemi',0)
            or getattr(e.sl[i],'arrival',None)=='phrygian'):
            return old(r,i,protect)
        lines,seconds=r.context
        cue=sorted({line[-1][0] for line in lines if len(line)>1 and (1.-line[-1][2])*seconds<.075})
        if not cue:
            return old(r,i,protect)
        if mask is not None:
            if i==mask:
                with hide_age(r):
                    return old(r,i,protect)
            return old(r,i,protect)
        shadow=clone(r)
        with hide_age(shadow):
            old(shadow,i,protect)
        old(r,i,protect)
        assert r.log[-1].get('next')==shadow.log[-1].get('next')
        played=e.path[i:i+2]
        other=shadow.env.path[i:i+2]
        r.log[-1]['age27']=dict(actual=played,hidden=other,cue=cue,
                                changed=played!=other,entry=played[0]!=other[0])
    with patch.object(voice11.Player,'prepare',paired):
        yield


def capture(spec):
    with inspect():
        try:
            p=reader.round026(**spec['cfg'])
        except reader.NoReading as ex:
            return dict(spec,declined=[s['stage'] for s in ex.args[1]])
    report=reader.performance(p)
    rows=[]
    for i,phase in scope(p):
        j=report['joins'][i-1]
        r=row(p,j)
        v=p['voicelines'][r['slot']]
        rows.append(dict(r,phase=phase,age=v.get('age27')))
    return dict(spec,sha=report['midi'],rows=rows)


def main():
    check()
    known=json.loads((OUT/'ordinary.json').read_text())
    prior={s['cfg']['seed']:s['sha'] for s in known}
    data=[]
    for spec in [*requests(),*opened()]:
        x=capture(spec)
        seed=x['cfg']['seed']
        if seed in prior:
            assert prior[seed]==x['sha']
        data.append(x)
        if len(data)%8==0:
            print(len(data),sum('sha'in v for v in data),flush=True)
            save(OUT/'partial.json',data)
    save(OUT/'cue.json',data)
    counts={}
    examples=[]
    for t in data:
        for x in t.get('rows',[]):
            a=x['age']
            count=counts.setdefault(x['phase'],Counter())
            count['all']+=1
            if a:
                count['cue']+=1
                count['changed']+=a['changed']
                count['entry']+=a['entry']
                if a['changed']:
                    examples.append(dict(cfg=t['cfg'],name=t['name'],row=x,sha=t['sha']))
    print(counts,overview(data[len(known):]))
    save(HERE/'cost.json',dict(player=PIN,code=digest(HERE/'cost.py'),raw=digest(OUT/'cue.json'),
         unchanged_closed=len(known),open_played=sum('sha'in d for d in data[len(known):]),
         roles=counts,examples=examples,open_panel=overview(data[len(known):])))


if __name__=='__main__':
    main()
