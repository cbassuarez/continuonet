"""Follow the existing contact ledger and movement calls on previously replayed R165 scores."""
from pathlib import Path
from collections import Counter
from unittest.mock import patch
import json,sys,gzip
D=Path(__file__).resolve().parent
P=D.parent
L=P.parent/'local'/D.name
sys.path[:0]=[str(P/('round'+n))for n in ('165','163','095')]
from capture163 import run,load,digest,verify
from transfer165 import sources
import cross95

def cases(tag):
    if tag=='natural':return dict(sources('natural')),load('165','natural',sources)
    assert tag=='style'
    return dict(cross95.cases()),cross95.read('165')

def perform(c):
    import reader,keyaudit
    from r022.movement import movement22
    calls=Counter()
    saved=movement22.forward
    def observe(*a,**kw):
        frame=sys._getframe(1)
        origin=[]
        for _ in range(4):
            if frame is None:break
            origin.append(frame.f_globals.get('__name__','?').split('.')[-1]+'.'+frame.f_code.co_name)
            frame=frame.f_back
        calls['/'.join(origin)]+=1
        return saved(*a,**kw)
    with patch.object(movement22,'forward',observe):
        p=reader.chains(**c)
    notes,tempo,ppq=keyaudit.decode(reader.verified24(p))
    ledger=reader.performance(p)
    assert ppq==960 and ledger['seed']==c['seed'] and ledger['primary']==c['key']
    assert sorted((k['start'],k['stop'],k['pitch'],k['track'])for k in ledger['contacts'])==notes
    assert not ledger['summary']['physical']['missing']
    roles=Counter();hands=Counter();assignment=Counter()
    for k in ledger['contacts']:
        roles[k['line']['role']]+=1;hands[k['hand']]+=1;assignment[k['line']['status']]+=1
        assert k['physical']['segments']and all(1<=s['finger']<=5 for s in k['physical']['segments'])
    joins=[]
    for u in ledger['joins']:
        i=u['event']
        z=ledger['events'][i]
        joins.append(dict(i=i,boundary=z['boundary'],R=u['R'],L=u['L'],motion=z['movement'],
                          cadence=z['meter'].get('kind'),accent=z['meter']['strength']))
    assert ledger['registration']==p['registration']
    return dict(midi=ledger['midi'],rank=p['registration'],instrument=c['instrument'],calls=calls,roles=roles,
        hands=hands,attribution=assignment,summary=ledger['summary'],joins=joins,seal=digest(ledger),
        contacts=[[n['event'],n['pitch'],n['track']]for n in ledger['contacts']])

def capture(tag):
    jobs,prior=cases(tag)
    spec=run.init('165')
    outputs={}
    for label,c in jobs.items():
        r=perform(c)
        assert r['midi']==prior[label]['midi'],label
        outputs[label]=r
        if len(outputs)%48==0:print(tag,len(outputs),flush=True)
    run.write(L/(tag+'.json.gz'),dict(input=digest(jobs),reader=spec['after_sha256'],rows=outputs))

def issued(tag):
    jobs,prior=cases(tag)
    doc=json.loads(gzip.decompress((L/(tag+'.json.gz')).read_bytes()))
    assert doc['input']==digest(jobs)and doc['reader']==json.loads((P/'round165/candidate.json').read_bytes())['after_sha256']
    assert doc['rows'].keys()==jobs.keys()
    for name,z in doc['rows'].items():
        assert z['midi']==prior[name]['midi']
    return doc['rows']
if __name__=='__main__':capture(sys.argv[1])
