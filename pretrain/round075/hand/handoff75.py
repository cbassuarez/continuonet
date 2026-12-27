"""Recheck every R044 right hand warning in the pulse panels on real assigned keys."""
from pathlib import Path
import sys,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]/'round071/hand'))
from batch71 import earlier,pan,jobs
from transfer71 import cases as sample
requests={'071':['pilot','transfer'],'073':['transfer'],'075':['transfer']}
def cases(version):
    for mode in requests[version]:
        r='073'if version=='075'else version
        data=json.loads((D.parents[1]/('round'+r)/'hand'/(mode+'.json')).read_bytes())
        for key,row in data['results'].items():
            for tag,issues in row['issues']:
                assert issues==['motion']
                yield tag,dict((jobs if mode=='pilot' else sample)(key))[tag]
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
        i,j,role,rank,m,n=fail
        # A corrected B natural can introduce an additional, earlier cantizans.
        ok,=[x for x in marks if x[:2]==(i,j) and back44.physical(p,x)]
        assert all(x[-1]-x[-2]==1 and x[2]=='cantizans' for x in marks if x!=fail)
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
    assert len(results)==len(requests[version])
    target=D/('handoff'+version+'.json')
    target.write_text(json.dumps(dict(archive=spec['after_sha256'],rows=results),indent=1)+'\n')
    print(version,[(k,r['motion'],r['overlapMs'])for k,r in results.items()])

if __name__=='__main__':examine(sys.argv[1])
