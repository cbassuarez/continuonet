"""All primary examples come from normal Play. Reissue the same plan as a separate parity check."""
from pathlib import Path
import json,sys
D=Path(__file__).resolve().parent
L=D.parents[1]/'local/round065'
sys.path.insert(0,str(D.parent))
from round024.takes import reading
from round054.regression import capture as audit
version=sys.argv[1]
assert version in ('064','065')
spec=audit.read(D.parent/('round'+version)/'candidate.json')
player=L.parent/('round'+version)/spec['source']
audit.check(player,version,spec['after_sha256'])
import reader,keyaudit,substitution15,mr09,record
from r029 import join29
from r055 import guard55
from r044 import back44
out=L/('takes-'+player.name)
out.mkdir(exist_ok=True)
bank=dict(checkpoint=spec['checkpoint'],takes={})
report=dict(checkpoint=spec['checkpoint'],cases={},matched=[],memoryPairs=[],promptParity={})
trials=audit.read(D.parent/'round054/trials/panel.json')
tests=[('block',4,648430,2),('minor',4,648430,2),('crossing',8,653623,2),('brush',12,653983,2),
       ('gather',18,633064,2),('dyad',0,622013,1),('control',0,622003,1)]
def measure(p):
    midi=reader.verified24(p)
    ns,tempo,ppq=dec=keyaudit.decode(midi)
    hands=p['fingering']['assignments']
    assert substitution15.verify(*dec,hands) and keyaudit.scan(*dec)['passed']and ppq==960
    assert mr09.verify(p,dec)==p['mr09']['joined']
    assert reader.performance(p)['midi']==audit.digest(midi)
    assert all(back44.physical(p,m)for m in back44.motions(p))
    return midi,hands
for name,idx,seed,target in tests:
    tag='source-r065-'+name
    cfg=dict(trials[idx]['jobs']['single'],seed=seed)
    if name=='minor':cfg['text']=cfg['text'].replace('85n3','853')
    assert all(k not in cfg for k in ('stroke','study','ending','pince'))
    p=reader.chains(**cfg)
    midi,hands=measure(p)
    required=join29.sevenths(p,None)
    join29.complete(p,required,hands)
    checks=[]
    for slot,rule in required.items():
        s,t=p['structure'][slot:slot+2]
        checks.append(dict(slot=slot,bass=s['b'],to=t['b'],quality=rule['degree'],before=s['voicing'],
                    after=t['voicing'],coverage=[v/join29.MS for v in guard55.coverage(p,slot)]))
    if name in ('block','minor'):
        assert len(checks)==1 and checks[0]['quality']==('V'if name=='block'else'v')
        assert min(checks[0]['coverage'])>=80
    q=dict(reading(p),rounds=cfg.get('passes',1))
    bank['takes'][tag]=dict(config=cfg,take=q)
    trace=p['round024']
    sound=trace['performance54']
    extras=[]
    sec=record.clock(p)[1]
    for v in p['voicelines']:
        g=v.get('flow54')
        if not g:continue
        for t,m in g.get('extra62',[]):
            lead=g['pitches'][g['times'].index(t)]
            row,=[r for r in hands if (r['tick'],r['pitch'],r['track'])==(t,m,2)]
            extras.append(dict(at=sec(t/960),off=sec(row['end']/960),key=m,lead=lead,finger=row['finger']))
    case=dict(seed=p['seed'],instrument=p['instrument'],sha256=audit.digest(midi),events=len(p['bass']),
          seconds=q['length'],contacts=len(hands),archive=spec['checkpoint'],joins=checks,performance=sound,extras=extras)
    case['cells']=[dict(times=[sec(t/960) for t in f['times']],pitches=f['pitches'],gate=f['gate'],
                groups=[z for z in f.get('extra62',[])],mode=f['mode'])
            for v in p['voicelines'] if (f:=v.get('flow54'))]
    assert sound['explicit']==False
    assert sound['status']=='played' and sound['roll']
    if version=='065':
        entry=p['voicelines'][target]['flow54']
        tick=entry['times'][0]
        group=[(r['pitch'],r['finger'],sec(r['end']/960))for r in hands if r['tick']==tick and r['track']==2]
        n=len(group)
        assert n==dict(dyad=2,gather=2,control=1).get(name,3)
        assert len({x[1] for x in group})==len({x[0]for x in group})==n
        assert min(x[2]for x in group)-sec(tick/960)>.032
        case['entry']=dict(event=target,at=sec(tick/960),keys=sorted(group),law=entry['entry65'],lead=entry['pitches'][0])
        if name=='crossing':assert sound['roll']['bridge']=='neighbor'
        plan={k:v for k,v in sound['wanted_roll'].items()if k!='clock'}
        # Replay what the player actually achieved, including a plain
        # ending if the original combined proposal did not fit.
        ending=sound.get('ending',{}).get('mode','plain')
        prompted=reader.chains(**cfg,stroke=plan,ending=ending)
        again,other=measure(prompted)
        assert again==midi and other==hands
        same=dict(sameMidi=True,sameHands=True,plan=plan,ending=ending)
        if sound.get('wanted_end') and ending!=sound['wanted_end']:
            attempt=reader.chains(**cfg,stroke=plan,ending=sound['wanted_end'])
            a=attempt['round024']['performance54']
            same['unrealized']=dict(ending=sound['wanted_end'],status=a['status'],attempts=a['attempts'])
            assert a['status']=='declined'
        report['promptParity'][name]=same
    report['cases'][tag]=case
    (out/(tag+'.mid')).write_bytes(midi)
    print(name,case['sha256'][:10],len(hands),'at',round(q['bass'][target],2),'extra',[round(v['at'],3)for v in extras],flush=True)
    report['memoryPairs'].append(dict(name=name,event=target,ids=[tag],at=q['bass'][target]))
report['workerCount']=len(report['cases'])
(out/'source.json').write_bytes(audit.jsonbytes(bank))
(D/('takes.json'if version=='065'else'before.json')).write_text(json.dumps(report,indent=1)+'\n')
