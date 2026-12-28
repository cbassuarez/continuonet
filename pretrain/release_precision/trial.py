"""Single-thread native paired precision check for sealed R165. Run with -B."""
from common import *
import platform, time, io
from collections import Counter, defaultdict
from itertools import permutations
from statistics import median
from contextlib import nullcontext
from unittest.mock import patch

# Independently authored exercise families. Never used to fit scales, which see weights only.
FAMILIES = [
 ('skip','F','3/4','chaconne','F3*1 A2*2 | Bb2*3 | D3*2 G2*1 | C3*3 | F2*3'),
 ('lower','Cm','4/4','air','C3*2 Bb2*2 | Ab2:763*2 G2:85n3*2 | Eb3*1 F3*1 G2:n3*2 | C3*4'),
 ('held','D','2/2','gavotte','D3*4 | B2*8 | E3*2 A2*2 | F#3:6*2 A2*2 | D3*4'),
 ('twin','Gm','6/8','sicilienne','G2*1.5 D3:#*1.5 | Eb3*1.5 Bb2*1.5 | C3*3 | D3:#3*3 | G2*3'),
 ('counter','G','3/2','sarabande','G2*2 B2:6*4 | A2*2 D3*2 C3*2 | E3*6 | D3*4 G2*2'),
 ('pedal','Am','3/4','passacaille','A2*6 | A2:6*3 | D3*2 C3*1 | B2:6*3 | E3:#*3 | A2*3'),
 ('echo','Bb','2/4','air','Bb2*1 F3*1 | D3:6*2 | Eb3*1 F3*1 | G2*2 | C3*1 F3*1 | Bb2*2'),
 ('leap','Em','4/4','toccata','E2*2 B2:#*2 | E3*2 G2*2 | C3*4 | A2*1 F#3:6*1 B2:#*2 | E3*4'),
 ('arc','A','3/4','chaconne','A2*3 | E3*2 D3*1 | F#3*3 | D3*2 B2*1 | C#3:6*3 | E3*3 | A2*3'),
 ('turn','Dm','6/8','sicilienne','D3*3 | F3*1.5 Bb2*1.5 | G2*3 | C3*1.5 G2*1.5 | A2:#*3 | D3*3'),
]
def requests():
    for i,(name,key,meter,style,score) in enumerate(FAMILIES):
        for j in range(6):
            yield name,dict(key=key,meter=meter,style=style,text=score,passes=(1,1,1,1,2,1)[j],
                    school=('continuo','diruta','santamaria','couperin')[(i+j)%4],
                    instrument='organ' if j==1 else 'harpsichord',seed=635920+i*6+j,
                    timing='micro',closing='key',florid=(0,.75,.5,1,1,.75)[j],bpm=(70,66,96,56,84,105)[j])

class RowInt8:
    def __init__(self,q,scale):
        self.q, self.scale = q, scale
        assert q.dtype==np.int8 and scale.dtype==np.float32 and np.all(scale>0)
    def __matmul__(self,x):
        # Weight only. Context is float64. No speed claim for a native integer kernel.
        assert x.dtype==np.float64
        return (self.q @ x)*self.scale

def prepare():
    f32 = {k:x.astype(np.float32) for k,x in stock.items()}
    pack={}
    for k,x in stock.items():
        sc=np.max(np.abs(x),axis=1)/127
        sc=np.where(sc==0,1,sc).astype(np.float32)
        pack[k]=np.rint(x/sc[:,None]).clip(-127,127).astype(np.int8)
        pack[k+'_s']=sc
    w={'f64':stock}
    blobs={'f64':(P/MODEL).read_bytes()}
    for name,param in [('f32',f32),('q8',pack)]:
        path=D/(name+'.npz')
        np.savez(path,**param)
        blobs[name]=path.read_bytes()
        with np.load(path,allow_pickle=False) as z:
            assert all(np.array_equal(x,z[k]) for k,x in param.items())
            w[name]={k:z[k] if name=='f32' else RowInt8(z[k],z[k+'_s']) for k in stock}
    sizes={}
    with zipfile.ZipFile(ZIP) as z:
        base = z.getinfo(MODEL).compress_size
    for name,blob in blobs.items():
        with zipfile.ZipFile(io.BytesIO(),'w') as z:
            z.writestr(zipfile.ZipInfo(MODEL),blob,zipfile.ZIP_DEFLATED)
            transfer=z.getinfo(MODEL).compress_size
        if name=='f64': assert transfer==base
        with np.load(io.BytesIO(blob),allow_pickle=False) as data:
            raw=sum(x.nbytes for x in data.values())
        sizes[name]=dict(sha=digest(blob),raw_bytes=raw,npz_bytes=len(blob),zip_member_bytes=transfer,
                         savings=base-transfer,archive_savings_pct=100*(base-transfer)/ZIP.stat().st_size)
    return w,sizes

def canonical(data):
    return json.dumps(data,sort_keys=True,allow_nan=False,default=lambda x:x.tolist(),separators=(',',':')).encode()
def stamp(data):return digest(canonical(data))
def solve(name,c):
    with (nullcontext() if name=='f64' else patch.object(play,'selected',lambda:W[name])):
        t=time.perf_counter_ns()
        try: p=reader.chains(**c)
        except ValueError as e:
            return dict(refused=type(e).__name__+': '+str(e)[:180],ms=(time.perf_counter_ns()-t)/1e6)
        ms=(time.perf_counter_ns()-t)/1e6
        raw=reader.verified24(p)
        notes,tempo,ppq=keyaudit.decode(raw)
        assert p['seed']==c['seed'] and ppq==960 and p['round024']['model']=='R165'
        assignments=p['fingering']['assignments']
        assert sorted((n['tick'],n['end'],n['pitch'],n['track']) for n in assignments)==notes
        trajectory=[(r['profile'],r['strand'],r['action'],r['mode']) for r in p['trajectory']]
        return dict(ms=ms,midi=digest(raw),notes=stamp(notes),keys=len(notes),clock=stamp(tempo),
                    registration=stamp(p['registration']),fingers=stamp(p['fingering']),policy=stamp(trajectory),
                    pitches=stamp([(m,tr)for a,b,m,tr in notes]),attacks=stamp([(a,tr) for a,b,m,tr in notes]),
                    releases=stamp([(b,tr) for a,b,m,tr in notes]))

def deterministic(r):
    return {k:v for k,v in r.items() if k!='ms'}

def shadow(case,rows):
    # Isolate head drift on the exact same float64 contexts outside the timed run.
    def hook(base,ctx,noise,head,params,trace):
        assert params is stock
        winner,logits=native_choose(base,ctx,noise,head,params,trace)
        assert np.isfinite(logits).all()
        p=play.hist.softmax(logits)
        for name in ['f32','q8']:
            other,y=native_choose(base,ctx,noise,head,W[name],None)
            assert np.isfinite(y).all()
            rows[name][head].append((float(np.max(np.abs(y-logits))),float(np.max(np.abs(play.hist.softmax(y)-p))),
                                     int(np.argmax(logits)!=np.argmax(y)),int(other!=winner)))
        return winner,logits
    with patch.object(play,'choose',hook):
        return solve('f64',case)

def interval(xs):
    rng=np.random.default_rng(261227)
    boot=rng.choice(xs,size=(12000,len(xs)),replace=True)
    return [float(x) for x in np.quantile(np.median(boot,axis=1),[.025,.975])]

def summarize(records):
    out={}
    for name in W:
        same=[r for r in records if 'refused' not in r[name] and 'refused' not in r['f64']]
        diffs={k:[r['input']['seed'] for r in same if r['f64'][k]!=r[name][k]]
               for k in ('midi','notes','pitches','attacks','releases','clock','fingers','registration','policy')}
        byfam={}
        for family,*_ in FAMILIES:
            block=[r for r in same if r['family']==family]
            if block:byfam[family]=100*median([r[name]['ms']/r['f64']['ms']-1 for r in block])
        refused=[r['input']['seed'] for r in records if 'refused' in r[name]]
        out[name]=dict(matched=len(same),refused=refused,total_keys=sum(r[name]['keys'] for r in same),
            changed=diffs,median_ms=median(r[name]['ms'] for r in same),family_median_delta_pct=byfam,
            median_delta_pct=median(byfam.values()),bootstrap_95_delta_pct=interval(list(byfam.values())))
    return out

W,sizes=prepare()
cases=list(requests())
assert len(cases)==len({c['seed'] for _,c in cases})==60
modes=list(permutations(W))
print('seal',stamp(cases),sizes,flush=True)
(D/'inputs.json').write_bytes(canonical(cases))
neg={name:solve(name,dict(control(),instrument='invalid')) for name in W}
assert all('refused' in r for r in neg.values()) and len(set(r['refused'] for r in neg.values()))==1
pilot={name:solve(name,control()) for name in W}
assert pilot['f64']['midi']=='6eb92788b37ffe7997c49463a781190849d379f609445df5a37d8d897eb86721'
records=[]
for i,(family,c) in enumerate(cases):
    order=modes[(i%6+i//6)%6]
    record={'family':family,'input':c,'order':order}
    for name in order:record[name]=solve(name,c)
    records.append(record)
    if i%6==5:print('complete',family,i+1,flush=True)
(D/'timing.json').write_bytes(canonical(records))
rows={name:defaultdict(list) for name in ['f32','q8']}
for record in records:
    ref=shadow(record['input'],rows)
    assert deterministic(ref)==deterministic(record['f64'])
diag={}
for name,heads in rows.items():
    diag[name]={}
    for head,items in heads.items():
        a=np.asarray(items)
        diag[name][head]=dict(calls=len(items),max_logit_delta=a[:,0].max(),max_prob_delta=a[:,1].max(),
            argmax_changes=int(a[:,2].sum()),sample_changes=int(a[:,3].sum()))
    assert set(heads)==set(stock)
report=dict(archive=digest(ZIP.read_bytes()),archive_bytes=ZIP.stat().st_size,policy=files[MODEL],
            weights=sum(x.size for x in stock.values()),platform=platform.platform(),python=sys.version,
            numpy=np.__version__,bank=stamp(cases),negative=neg,development=pilot,
            sizes=sizes,diagnostics=diag,results=summarize(records))
(D/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
print(json.dumps(dict(results=report['results'],diagnostics=diag),indent=1))
