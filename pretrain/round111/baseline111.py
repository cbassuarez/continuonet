"""One ordinary mixed workload with actual reader retries and final verification."""
import sys,os,json,cProfile,time,gc,statistics
from pathlib import Path
from collections import Counter
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path[:0]=[str(D.parent/'round110'),str(D.parent/'round106')]
from requests110 import examples,run,verify,jobs,pan
from sections106 import selection
def scores():
    for code,c in selection('dev'):
        if c['seed']==435017:yield 'repeat-'+code[2],c
        if code[0]=='Folia'and code[1]==7:yield 'held-'+code[2],c
        if code[0]=='Chaconne'and code[1]==7 and code[2]=='plain':yield 'dance',c
    for c in examples():
        if c['seed']==961224:yield 'pulse',c
    yield 'compound',jobs('common')['071-0']
def proof(p,c):
    import reader,copy
    verify(p,c)
    fields=copy.deepcopy(p['round024'])
    for x in ('model','evidence'):del fields[x]
    # Reader tag changes. Keep the entire rest of the bound record.
    return dict(midi=fields['sha256'],trace=pan.fp(fields),
        fingers=pan.fp(p['fingering']),actions=pan.fp(p['actions']),
        voices=pan.fp(p['voicelines']),harmony=pan.fp(p['structure']),
        tempo=pan.fp(p['trajectory']),cadence=pan.fp(p['cadential']),
        cp=pan.fp(p['counterpoint']),n=len(p['actions']))
def main(v,mode):
    spec=run.init(v)
    import reader
    samples=dict(scores())
    start=time.perf_counter()
    prof=cProfile.Profile()
    out={}
    reader.chains(**samples['pulse'])
    t1=time.perf_counter()
    if mode=='profile':prof.enable()
    for k,c in samples.items():
        gc.collect();t=time.perf_counter();cpu=time.process_time()
        p=reader.chains(**c);a=time.perf_counter();spent=time.process_time()-cpu
        measure=proof(p,c)
        b=time.perf_counter()
        out[k]=dict(**measure,read=a-t,cpu=spent,verify=b-a)
        print(k,len(p['actions']),round(a-t,4),round(b-a,4),flush=True)
    if mode=='profile':
        prof.disable()
        prof.dump_stats(str(L/(v+'.prof')))
    total=time.perf_counter()-t1
    print('overall',total,flush=True)
    doc=dict(archive=spec['after_sha256'],requests=pan.fp(samples),samples=out,total=total,initial=t1-start)
    (L/f'{v}-{mode}.json').write_text(json.dumps(doc,indent=1)+'\n')
if __name__=='__main__':main(*sys.argv[1:])
