"""Check each token in its original runtime spelling. Bound float differences separately."""
from pathlib import Path
import sys,json,hashlib,math,wave
D=Path(__file__).resolve().parent
L=D.parents[2]/'local/round053/voices'
def load(p):return json.loads(p.read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
def verify(v):
    assert v['digest']==sha(json.dumps(v['body'],allow_nan=False,sort_keys=True,separators=(',',':')).encode())

def main():
    report=load(D/'sound.json')
    assert not report['errors'] and len(report['pairs'])==2
    source=L/('takes-player-'+report['checkpoint'][:12])
    results={}
    for name,r in report['jobs'].items():
        assert r['drift']<1e-8 and r['codecError']<=.002501
        hands=load(source/(name+'-hands.json'))
        entries=[]
        for i,(native,part) in enumerate(zip(hands,r['entries'],strict=True)):
            worker=load(L/(name+'-worker-'+str(i)+'.json'))
            assert native==worker
            verify(worker)
            verify(native)
            assert worker['digest']==part['hand']
            x,y=native['body'],worker['body']
            rounding=[]
            for j,(a,b) in enumerate(zip(x['history30'],y['history30'],strict=True)):
                if a==b:continue
                u,v=a['x'][4],b['x'][4]
                assert math.nextafter(u,v)==v
                rounding.append(dict(index=j,seconds_log_difference=abs(u-v)))
                a['x'][4]=v
            assert x==y
            entries.append(dict(equal_digest=native['digest']==worker['digest'],rounding=rounding))
        results[name]=entries
    for pair in report['pairs']:
        assert pair['identicalIntervening']>30
        for k in ('sound','cueSound'):
            v=pair[k]
            assert v['difference']>.001 and v['difference']>100*v['control']
    for name,p in report['files'].items():
        path=L/(name+'.wav')
        assert sha(path.read_bytes())==p['sha256']
        with wave.open(str(path)) as w:assert w.getframerate()==44100 and w.getnchannels()==2
    (D/'validation.json').write_text(json.dumps(results,indent=1)+'\n')
    print('verified',len(results),sum(len(y['rounding']) for x in results.values() for y in x))
if __name__=='__main__':main()
