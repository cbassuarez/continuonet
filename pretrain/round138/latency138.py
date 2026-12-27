"""Time native returns, with identical incoming fingers. No sample or network latency."""
from pathlib import Path
from time import perf_counter_ns, process_time_ns
from statistics import median
from math import ceil
import sys,json,gzip,subprocess
from contextlib import ExitStack
from concurrent.futures import ProcessPoolExecutor
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent/'round137'))
from new137 import run,cases,verify

def open_reader(v):
    global raw
    spec=run.init(v)
    raw=json.loads(gzip.decompress((L.parent/'round137'/f'{v}-new.json.gz').read_bytes()))
    assert raw['checkpoint']==spec['checkpoint']
    return spec

def time_one(k,a,b):
    import reader
    p=reader.chains(**a)
    after=p['round024']['join29']['after']
    ref=raw['rows'][k]
    assert after['digest']==ref['before']
    req=dict(b,continuation=dict(after=after,keep=None))
    start=perf_counter_ns()
    cpu=process_time_ns()
    try:result=reader.chains(**req)
    except ValueError:
        result=None
    durations=[round((clock()-prior)*1.e-6,3)for clock,prior in
               ((process_time_ns,cpu),(perf_counter_ns,start))]
    if result is None:assert 'failed'in ref
    else:
        assert result['round024']['join29']['after']['digest']==ref['after']
        assert verify(result,req)['midi']==ref['midi']
    return [after['digest'],ref.get('midi'),*durations]

def sample(v):
    m=open_reader(v)
    rows={k:time_one(k,a,b)for k,a,b in cases()}
    run.write(L/f'{v}-latency.json.gz',dict(source=m['after_sha256'],rows=rows))

def interleave():
    # Never run the two timed calls simultaneously. Alternate the first
    # reader within each family so a busier machine cannot favor a block.
    with ExitStack()as ctx:
        order=('128','138')
        readers={v:ctx.enter_context(ProcessPoolExecutor(max_workers=1))for v in order}
        records={v:dict(source=readers[v].submit(open_reader,v).result()['after_sha256'],rows={})for v in order}
        for i,(k,a,b)in enumerate(cases()):
            for v in order if i%2==0 else order[::-1]:
                rows=records[v]['rows']
                rows[k]=readers[v].submit(time_one,k,a,b).result()
            if (i+1)%16==0:print(i+1,k,flush=True)
        for v in order:run.write(L/f'{v}-paired.json.gz',records[v])

def summary(x):
    return dict(median=round(median(x),2),p90=round(sorted(x)[ceil(.90*len(x))-1],2),max=round(max(x),2))

def analyze(v='138',tag='latency'):
    def load(t):
        data=json.loads(gzip.decompress((L/f'{t}-{tag}.json.gz').read_bytes()))
        assert data['source']==json.loads((D.parent/f'round{t}'/'candidate.json').read_bytes())['after_sha256']
        return data['rows']
    a,b=load('128'),load(v)
    assert list(a)==list(b) and len(b)==128
    assert all(a[k][0]==b[k][0] and b[k][1] and a[k][1]in(None,b[k][1]) for k in a)
    record={}
    for group,pred in [('all',lambda k:True),('unchanged',lambda k:a[k][1]),('recovered',lambda k:not a[k][1])]:
        keys=[k for k in a if pred(k)]
        g=record[group]=dict(n=len(keys))
        for i,name in enumerate(('cpu_ms','wall_ms'),2):
            g[name]=dict(parent=summary([a[k][i]for k in keys]),candidate=summary([b[k][i]for k in keys]),
                          paired_delta=summary([b[k][i]-a[k][i]for k in keys]))
    return record

if __name__=='__main__':
    if sys.argv[1:]==['--paired']:
        interleave()
        print(analyze(tag='paired'))
    elif sys.argv[1:]:sample(sys.argv[1])
    else:
        for v in ('128','138'):
            subprocess.run([sys.executable,'-IB',__file__,v],check=True)
        print(analyze())
