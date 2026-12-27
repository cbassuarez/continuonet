"""How much of a positive score comes from the same passage written twice?"""
from pathlib import Path
import sys,json
from collections import Counter
from hashlib import sha256
from xml.etree import ElementTree as ET
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import fit70 as fit
import observe70 as src
o=src.o

def identity(rows):
    voices=tuple(sorted((i,t,u,m,bool(f))for i,bar in enumerate(rows)for t,u,m,f in bar[1]))
    anchor=voices[0][3]if voices else 0
    shape=tuple((i,t,u,m-anchor,f)for i,t,u,m,f in voices)
    rhythm=tuple(sorted({(i,t)for i,t,u,m,f in voices if f}))
    return dict(literal=voices,shape=shape,rhythm=rhythm,first=tuple(t for i,t in rhythm if not i))

def audit(data):
    index=src.src.INFO
    targets={index[k]['mxl'].lstrip('./'):k for k in data}
    for k,raw in o.sources.members(o.sources.MXL,targets):
        d=index[k]
        assert sha256(raw).hexdigest()==d['sha256']
        part=ET.fromstring(o.sources.xml_bytes(raw)).findall('part')[d['part']-1]
        lo,hi=d['bounds']
        top=list(o.partbars(k,part,1))[lo:hi]
        for r in data[k]['observations']:
            if r['gap']!=4:continue
            i=r['bar'];k0=i-r['lag']
            before,after=[identity(top[j:j+2])for j in (k0,i)]
            for name in after:r[name]=before[name]==after[name]
            assert not r['literal']or r['shape']
            assert not r['shape']or r['rhythm']
            assert not r['rhythm']or r['first']

def test(data,meter):
    rows={k:[r for r in d['observations']if r['gap']==4]for k,d in data.items()
          if d['meter']==meter and d['panel']=='keys'}
    assert all(rows.values())
    labels=('recent','displaced','matched')
    result={}
    for held,readings in rows.items():
        train=[r for k,t in rows.items() if k!=held for r in t]
        weights=np.array([1/len(t)for k,t in rows.items() if k!=held for _ in t])
        weights/=weights.sum()
        def answers(seq):return np.array([int(v['target'][1]>0)for v in seq],dtype=float)
        forecast={}
        for label in labels:
            def design(seq):return np.array([fit.features(v,1,label)for v in seq],dtype=float)
            forecast[label]=design(readings)@fit.fit(design(train),answers(train),weights)
        y=answers(readings)
        k0={v['bar']-v['lag'] for v in readings}
        record=dict(pulses=len(y),formerBars=len(k0),conditions={})
        for filt in ('all','literal','shape','rhythm','first','exact'):
            keep=np.array([not bool(v.get(filt))for v in readings])
            record['conditions'][filt]=dict(pulses=int(keep.sum()),
              scores={v:fit.evaluate(forecast[v][keep],y[keep]) for v in labels}if keep.any()else None)
        result[held]=record
    summary={}
    for filt in ('all','literal','shape','rhythm','first','exact'):
        selected=[r['conditions'][filt]for r in result.values()if r['conditions'][filt]['pulses']]
        out=dict(works=len(selected),pulses=sum(v['pulses']for v in selected))
        if selected:
            out['mean']={name:np.mean([v['scores'][name]for v in selected],axis=0).tolist()for name in labels}
            out['wins']=[sum(v['scores']['matched'][j]<v['scores']['recent'][j]for v in selected)for j in (0,1)]
        summary[filt]=out
        print(meter,filt,out['works'],out['pulses'],[round(v[0],4)for v in out.get('mean',{}).values()],out.get('wins'))
    ref=json.loads((D/'results.json').read_bytes())['meters'][meter]['main']
    for v in labels:assert np.allclose(summary['all']['mean'][v],ref['mean'][v],atol=1.e-10,rtol=0.)
    return dict(summary=summary,works=result)
def main():
    data=fit.load()
    audit(data)
    panels={sig:test(data,sig)for sig in ('3/4','6/8')}
    pins={f:fit.sha(D/f)for f in ('COPY.md','copy70.py','results.json','fit70.py','observe70.py')}
    o.save(D/'copies.json',dict(pins=pins,meters=panels))
if __name__=='__main__':main()
