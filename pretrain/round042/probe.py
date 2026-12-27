"""Replay R030's selected positive controls without cue, lag or mode instructions at the return."""
from pathlib import Path
import sys,json,os,collections
from unittest.mock import patch
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D),str(D.parent),str(D.parent/'round029')]
from runner import init,L
from round024.takes import reading

def requests():
    src=L.parent/'round030/takes-player-aaf652a923e2/source.json'
    file=D/'cues.json'
    if not file.exists():
        tasks={}
        for name,case in json.loads(src.read_bytes())['takes'].items():
            if name.startswith('earlier-'):
                req=case['requests']
                del req[-1]['continuation']['recall']
                tasks[name]=req
        file.write_text(json.dumps(tasks,indent=1)+'\n')
    return json.loads(file.read_bytes())

def play(req):
    import reader
    chain=[]
    after=None
    for cfg in req:
        p=reader.chains(**dict(cfg,continuation=dict(cfg['continuation'],after=after)))
        reader.verified42(p)
        after=p['round024']['join29']['after']
        chain.append(p)
    return chain

def job(p):return p['round024']['join29']
def history(p):return job(p)['after']['body']['history30']
def contacts(p):
    b=job(p)['after']['body']
    start=b['starts'][-1]
    return sorted((n['tick']-start,n['end']-start,n['pitch'],n['track']) for n in b['physical']['rows'] if n['tick']>=start)

def target(p,k=1):
    u,v=(round(t*960) for m,t,*_ in p['bass'][k:k+2])
    return [m for a,b,m,h in contacts(p) if h==2 and u<=a<v]

def run(root):
    reader=init(root)
    from r042 import memory42 as mem
    from r029.contact import contact29
    from r024.ledger24 import fingerprint
    res={}
    for name,req in requests().items():
        line=play(req)
        p=line[-1]
        trace=p['round024']
        report=trace.get('memory42')
        after=job(line[-2])['after']
        leg=history(line[-2])
        cfg=req[-1]
        with_earlier=dict(cfg,continuation=dict(cfg['continuation'],after=after))
        modes={}
        for mode in ['cue-muted','recent','timing','prior-muted','zero']:
            def control(xs,lag):return 0 if mode=='zero' else mem.net.score(xs,lag,mode)
            with patch.object(mem,'correction',control):
                q=reader.chains(**with_earlier)
                reader.verified42(q)
                modes[mode]=dict(upper=target(q),midi=job(q)['source'],fingers=fingerprint(q['fingering']))
        for q in line:
            assert contact29._valid(job(q)['after']['body']['physical'])
        res[name]=dict(source=job(line[0])['source'],bridges=[job(q)['source'] for q in line[1:-1]],
                       preceding=[r['x'] for r in leg],upper=target(p),midi=job(p)['source'],fingers=fingerprint(p['fingering']),
                       report=report,controls=modes)
        print(name,report and report['status'],report and report['attempts'],target(p),flush=True)
    (L/('probe-'+Path(root).name+'.json')).write_text(json.dumps(res,indent=1)+'\n')
if __name__=='__main__':run(sys.argv[1])
