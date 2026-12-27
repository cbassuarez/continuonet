"""Verify each fresh reading and save the physical evidence outside the reader."""
from pathlib import Path
from collections import Counter
import sys,json,gzip
sys.path.insert(0,str(Path(__file__).resolve().parent))
from inputs90 import *
sys.path.insert(0,str(PRE/'round080'))
from panel80 import run,pan,mark
def capture(job):
    import reader, keyaudit, mr09, substitution15
    try:p=reader.chains(**job['cfg'])
    except ValueError as exc:return dict(declined=str(exc)[:300])
    raw=reader.verified24(p)
    notes,tempo,ppq=decoded=keyaudit.decode(raw)
    assignments=p['fingering']['assignments']
    assert ppq==960 and keyaudit.scan(*decoded)['passed']
    assert sorted((n['tick'],n['end'],n['pitch'],n['track'])for n in assignments)==notes
    assert substitution15.verify(*decoded,assignments)
    assert mr09.verify(p,decoded)==p['mr09']['joined']
    ledger=reader.performance(p)
    assert pan.sha(raw)==ledger['midi']
    assert ledger['primary']==job['cfg']['key']==p['key']
    assert all(n['primary']==p['key']for n in ledger['events'])
    assert sorted((r['start'],r['stop'],r['pitch'],r['track'])for r in ledger['contacts'])==notes
    health=ledger['summary']['physical']
    assert not health['missing']and not health['unresolved_exact']
    cadence=p['cadential']['cadences']
    ids=[r['approach']for r in cadence if r['kind']=='phrygian']
    expected=([6+8*i for i in range(job['cfg']['passes'])]if job['arm']=='sixth'else [])
    assert ids==expected,(job,ids)
    clock=keyaudit.clock(tempo)
    sites=[mark(p,i,notes,clock,ledger['contacts'])for i in ids]
    for t in sites:
        assert t['root']%12==job['goal'] and t['degree']==(4 if job['degree']=='V'else 3)
    shape=lambda slots:[{k:v for k,v in s.items()if k!='voicing'}for s in slots]
    acts=[dict(slot=n['i'],kind=n['kind'],pitch=n['m'],tick=round(960*n['on']),end=round(960*n['end']))
          for n in p['actions'] if n['hand']=='R']
    people=[]
    for i,(s,l)in enumerate(zip(p['structure'],p['voicelines'],strict=True)):
        r=dict(slot=i,on=round(s['t']*960),end=round((s['t']+s['d'])*960),
               strand=l.get('action'),type=l.get('type'),grip=s['voicing'])
        for k in ('continuation86','withdrawn88','offered83','renew85'):
            if l.get(k):r[k]=l[k]
        people.append(r)
    status=p['round024']
    return dict(midi=ledger['midi'],clock=tempo,score=pan.fp([p['key'],p['expanded'],p['bass'],
        p['meter'],p['instrument'],p['registration'],shape(p['structure'])]),
        hands=assignments,contacts=len(notes),upper=acts,segments=people,sites=sites,
        motion=p['counterpoint']['required_motion'],repair=status['details'].get('sixth80'),
        ending=(status.get('performance54')or{}).get('ending'))
def output(v):return L/(v+'.json.gz')
def collect(v):
    jobs=check()
    spec=run.init(v)
    import reader
    assert reader.chains is getattr(reader,'round'+v)
    records=[];totals=Counter()
    for j,job in enumerate(jobs):
        data=capture(job)
        records.append(dict(request=pan.fp(job),result=data))
        totals['jobs']+=1;totals['declines']+=int('declined'in data)
        totals['upper']+=len(data.get('upper',()))
        if j%20==19:print(v,totals,flush=True)
    run.write(output(v),dict(player=spec['after_sha256'],panel=hashfile(D/'inputs.json'),
                           script=hashfile(Path(__file__)),records=records))
def get(v):
    doc=json.loads(gzip.decompress(output(v).read_bytes()))
    assert doc['panel']==hashfile(D/'inputs.json')and doc['script']==hashfile(Path(__file__))
    assert doc['player']==json.loads((PRE/('round'+v)/'candidate.json').read_bytes())['after_sha256']
    results=[]
    for r,c in zip(doc['records'],check(),strict=True):
        assert r['request']==pan.fp(c)
        results.append(r['result'])
    return results
if __name__=='__main__':collect(sys.argv[1])
