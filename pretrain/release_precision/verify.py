"""Offline cross-check of saved report and reloaded artifacts. No fitting or reader rerun."""
from common import *
import io, re
cases=json.loads((D/'inputs.json').read_bytes())
report=json.loads((D/'summary.json').read_bytes())
runs=json.loads((D/'timing.json').read_bytes())
assert report['bank']==digest((D/'inputs.json').read_bytes())
assert report['archive']==digest(ZIP.read_bytes())
assert len(cases)==len(runs)==60
assert all((r['family'],r['input'])==(n,c) for r,(n,c) in zip(runs,cases))
families={n:c['text'] for n,c in cases}
assert len(families)==10
def profile(text):
    offsets=[]; beats=[]
    for word in text.replace('|',' ').split():
        k,acc,octave=re.match(r'([A-G])([b#]?)(\d)',word).groups()
        offsets.append({'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}[k]+12*int(octave)+{'#':1,'b':-1,'':0}[acc])
        beats.append(float(word.rsplit('*',1)[1]))
    return tuple(b/beats[0] for b in beats),tuple(a-offsets[0] for a in offsets)
assert len({profile(t) for t in families.values()})==len(families)
for family in families:
    assert len({tuple(r['order']) for r in runs if r['family']==family})==6
for name in ('q8','f32'):
    buf=io.BytesIO()
    params={}
    for head,x in stock.items():
        if name=='q8':
            sc=np.max(np.abs(x),axis=1)/127
            sc=np.where(sc==0,1,sc).astype(np.float32)
            params[head]=np.rint(x/sc[:,None]).clip(-127,127).astype(np.int8)
            params[head+'_s']=sc
        else:
            params[head]=x.astype(np.float32)
    np.savez(buf,**params)
    assert digest(buf.getvalue())==report['sizes'][name]['sha']
    buf.seek(0)
    with np.load(buf, allow_pickle=False) as data:
        for head,orig in stock.items():
            if name=='q8':
                assert data[head].dtype==np.int8 and data[head+'_s'].dtype==np.float32
                residual=orig-data[head]*data[head+'_s'][:,None]
                assert np.max(np.abs(residual)/data[head+'_s'][:,None]) <= .50001
            else:
                assert np.array_equal(data[head],orig.astype(np.float32))
    for r in runs:
        for key,val in r['f64'].items():
            if key!='ms':assert r[name][key]==val
    assert report['negative'][name]['refused']==report['negative']['f64']['refused']
    print(name,'equal',len(runs),'reads',sum(r[name]['keys'] for r in runs),'keys',
          sum(h['calls'] for h in report['diagnostics'][name].values()),'internal comparisons')
