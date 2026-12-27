"""Keep R044's right-only test intact and account for its exceptions in actual MIDI."""
from pathlib import Path
import json,sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from panel import jobs,pan,earlier,recover
from motion.audit import coverage,delta
def examine(version):
    spec=earlier.init(version)
    import reader,keyaudit,substitution15
    from r044 import back44
    results={}
    extra={}
    for name,cfg in cases(version,extra):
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
    assert len(results)==6 and len(extra)==4
    target=D/('handoff'+version+'.json')
    target.write_text(json.dumps(dict(archive=spec['after_sha256'],rows=results,new=extra),indent=1)+'\n')
    print(version,[(k,r['motion'],r['overlapMs'])for k,r in results.items()])

def cases(version,extra):
    for k in ['ordinary','fresh']:
        for (idx,arm,cfg),a,b in zip(jobs(k),recover('062',k),recover('063',k),strict=True):
            name=str(idx)+'-'+arm
            if a.get('issues') or b.get('issues'):
                assert a['issues']==b['issues']==['motion']
                yield name,cfg
            if 'roll' in b['trace'] and 'roll'not in a['trace']:
                r=json.loads(pan.encode(pan.capture(cfg)))
                assert r['raw']==(a if version=='062'else b)['raw']
                coverage(r)
                if version!='062':
                    extra[name]=dict(midi=r['raw'])
                    continue
                flow=b['trace']['roll']
                pos={round(s['t']*960):s['event'] for s in r['slots']}
                start=flow['event']
                stop=start+flow['count']
                previous=delta(r,b)
                excluded=[q for q in r['prior']if start<=pos[q[0]]<=stop]
                kept=[q for q in r['prior']if q not in excluded]
                outside=delta(dict(r,prior=kept),b)
                print(name,previous,kept,outside,flush=True)
                extra[name]=dict(midi=r['raw'],new=b['raw'],before=previous,inside=excluded,protected=kept,outside=outside)
if __name__=='__main__':examine(sys.argv[1])
