"""Keep R044's right-only test intact and account for its exceptions in actual MIDI."""
from pathlib import Path
import json,sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from capture68 import jobs,pan,earlier,get
from motion.audit import coverage,delta
def examine(version):
    spec=earlier.init(version)
    import reader,keyaudit,substitution15
    from r044 import back44
    results={}
    for name,cfg in cases(version):
        p=reader.chains(**cfg)
        raw=reader.verified24(p)
        ns,tempo,ppq=dec=keyaudit.decode(raw)
        hands=p['fingering']['assignments']
        assert ppq==960 and keyaudit.scan(*dec)['passed'] and substitution15.verify(*dec,hands)
        assert ns==pan.keys(hands)
        marks=back44.motions(p)
        fail,=[x for x in marks if not back44.physical(p,x)]
        ok,=[x for x in marks if back44.physical(p,x)]
        i,j,role,rank,m,n=fail
        assert j==i+1 and (role,rank,n-m)==('tenorizans',0,-2)
        assert ok[:3]==(i,j,'cantizans') and ok[-1]-ok[-2]==1
        a,b=p['structure'][i:j+1]
        t=round(b['t']*ppq)
        assert (a['voicing'][rank],b['voicing'][rank])==(m,n) and b['b']==n-12
        src,=[r for r in hands if (r['pitch'],r['end'],r['track'])==(m,t,2)]
        dst,=[r for r in hands if (r['pitch'],r['tick'])==(n,t)]
        bass,=[r for r in hands if (r['pitch'],r['tick'],r['track'])==(b['b'],t,0)]
        upper,=[r for r in hands if (r['pitch'],r['tick'],r['track'])==(ok[-1],t,2)]
        act,=[r for r in p['actions'] if r['m']==n and round(ppq*r['on'])==t]
        assert (act['i'],act['kind'],act['hand'])==(j,'cadential_octave','L')
        assert (dst['track'],dst['finger'],bass['finger'])==(1,1,5)
        clock=keyaudit.clock(tempo)
        overlap=round((clock(min(r['end']for r in [dst,bass,upper]))-clock(t))/(1000*ppq),3)
        assert overlap>80
        results[name]=dict(midi=pan.sha(raw),tick=t,motion=fail,other=ok,from_finger=src['finger'],
                bass=b['b'],track=dst['track'],finger=dst['finger'],action=act['kind'],overlapMs=overlap)
    assert len(results)>=8
    target=D/('handoff'+version+'.json')
    target.write_text(json.dumps(dict(archive=spec['after_sha256'],rows=results),indent=1)+'\n')
    print(version,[(k,r['motion'],r['overlapMs'])for k,r in results.items()])

def cases(version):
    for k in ['ordinary','fresh','new']:
        for (idx,arm,cfg),a,b in zip(jobs(k),get('067',k),get('068',k),strict=True):
            name=str(idx)+'-'+arm
            if a['issues'] or b['issues']:
                assert a['issues']==b['issues']==['motion']
                yield name,cfg
    import contrast68,later68,transfer68
    for panel in [contrast68,later68,*(transfer68.Panel(k)for k in transfer68.T)]:
        for (i,arm,cfg,c),a in zip(panel.jobs(),panel.get(version),strict=True):
            if a.get('issues'):
                assert a['issues']==['motion']
                yield str(i)+'-'+arm,cfg
if __name__=='__main__':examine(sys.argv[1])
