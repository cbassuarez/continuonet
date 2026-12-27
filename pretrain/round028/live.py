"""Replay the unseeded, winning requests with the site's Python bridge."""
from hashlib import sha256
import json,os,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
SITE=Path(os.environ.get('CONTINUONET_SITE',HERE.parents[2]/'cbassuarez.github.io'))
file=SITE/'public/labs/continuonet/bridge.py'
assert sha256(file.read_bytes()).hexdigest()==json.loads((HERE/'parity.json').read_bytes())['pins']['bridge']
source=HERE/((sys.argv[2] if len(sys.argv)>2 else 'live')+'.json')
live=json.loads(source.read_bytes())
player=Path(sys.argv[1]).resolve()
os.chdir(player)
sys.path.insert(0,str(player))
import reader,keyaudit,substitution15
assert json.loads((player/'r028/manifest.json').read_bytes())['sha256']==live['checkpoint']
scope={}
exec(compile(file.read_text(),str(file),'exec'),scope)
from unittest.mock import patch
generate=reader.chains

def replay(spec,x,sequence=None,audio=None):
    played=[]
    def capture(**kw):
        p=generate(**kw)
        played.append(p)
        return p
    with patch.object(reader,'chains',capture):
        result=json.loads(scope['realize'](json.dumps(spec)))
    p,=played
    trace=p['round024']
    assert reader.performance(p)['midi']==trace['sha256']==x['sha256']==result['sha256']
    assert p['seed']==x['seed']==result['seed']
    if audio:
        assert audio['closed'] and audio['contacts']==len(result['notes'])
        assert x['opts']==dict(rounds=3,last=True,count=4)
        assert audio['finish'][1:]==[4,3]
        assert abs(audio['finish'][0]-result['bass'][-1])<1e-8
        assert all(abs(u-v)<1e-8 for u,v in zip(audio['rounds'],result['bass'][:12:4],strict=True))
        for n,m in zip(audio['scheduled'],sorted(result['notes'],key=lambda r:r[1]),strict=True):
            assert all(abs(a-b)<1e-8 for a,b in zip(n,m,strict=True))
    if sequence is not None:
        sequence.append((p,x['opts']))
    return dict(seed=p['seed'],midi=result['sha256'],ground=trace.get('ground28'),
                approaches=[{k:n[k] for k in ('event','degree','clause','faults')}
                            for n in trace['details']['approaches']])

def continuous(sequence,live_row):
    # The transport discards the lead-in after the cut and trims existing releases.
    # Check the no-gap schedule against every observed landing time before scoring it.
    allkeys=[]
    tempo=[]
    assignments=[]
    offset=0
    arrivals=[]
    clipped=[]
    for p,opts in sequence:
        notes,t,ppq=keyaudit.decode(reader.verified28(p))
        assert ppq==960
        stop=opts['count']*opts['rounds']
        cut=round((p['length'] if opts['last'] else p['bass'][stop][1])*ppq)
        tempo.extend((offset+a,u) for a,u in t if a<cut)
        clock=keyaudit.clock(t)
        assignments_by_key={(n['tick'],n['end'],n['pitch'],n['track']):n for n in p['fingering']['assignments']}
        for a,b,k,h in notes:
            if not opts['last'] and clock(cut)-clock(a)<=10*1000*ppq:
                continue
            end=min(cut,b)
            if end<b:
                clipped.append(k)
            allkeys.append((offset+a,offset+end,k,h))
            finger=dict(assignments_by_key[a,b,k,h],tick=offset+a,end=offset+end)
            if 'transfer' in finger:
                tr=finger['transfer']
                finger['transfer']=dict(tr,start=offset+tr['start'],end=offset+tr['end'])
            assignments.append(finger)
        for j in range(opts['count']-1,stop,opts['count']):
            arrivals.append(offset+round(p['bass'][j][1]*ppq))
        offset+=cut
    time=keyaudit.clock(tempo)
    errors=[abs(time(t)/(ppq*1000000)-r['time']) for t,r in zip(arrivals,live_row['arrivals'],strict=True)]
    if max(errors)>.000001:
        return dict(gap=True,errors=errors)
    fixed=substitution15.verify(allkeys,tempo,ppq,assignments)
    scan=keyaudit.scan(allkeys,tempo,ppq)
    alternate=substitution15.solve(allkeys,tempo,ppq)
    return dict(contacts=len(allkeys),truncated=clipped,seconds_error=max(errors),original_fingers=fixed,
                solution=alternate['passed'],keys=scan['passed'],violations=scan['violations'][:3],
                failures=alternate['failures'][:3])


def evaluate(scores):
    report=dict(joins={})
    for k,r in scores.items():
        sequence=[]
        rows=[replay(x['config'],x,sequence,r.get('audio')) for x in r['winners']]
        join=report['joins'][k]=continuous(sequence,r)
        assert 'gap' not in join
        assert sum(len(row['approaches']) for row in rows)==3
        assert all(n['degree']==('V' if k=='major' else 'v') for row in rows for n in row['approaches'])
        if live.get('limit'):
            assert len(rows)==1 and join['solution'] and join['keys'] and join['original_fingers']
            assert not join['truncated']
            if 'audio' in r:
                assert join['contacts']==r['audio']['contacts']
        report[k]=rows
    return report


report=evaluate(live['scores'])
report['source']=sha256(source.read_bytes()).hexdigest()
if live.get('limit'):
    assert live['limit']==32
    assert all('audio' in r for r in live['scores'].values())
    report['matched']=evaluate(live['matched'])
c=json.loads((HERE/'frozen.json').read_bytes())['test'][52]['cfg']
report['retry']=replay(dict(c,tries=4),live['retry'])
dest=HERE/('playback.json' if source.stem=='live' else source.stem+'-playback.json')
if dest.exists():
    assert json.loads(dest.read_bytes())==report
else:
    dest.write_text(json.dumps(report,indent=2)+'\n')
print([(k,[r['seed'] for r in report[k]])for k in live['scores']],report['retry']['seed'])
