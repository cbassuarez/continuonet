"""Check the scheduled gestures regardless of whether a timing intervention fired."""
from pathlib import Path
from collections import Counter
import sys,json,gzip
sys.path.insert(0,str(Path(__file__).resolve().parent))
from requests92 import check,L,D,sha
sys.path.insert(0,str(D.parent/'round080'))
from panel80 import run,pan,mark
def measure(cfg):
    import reader,keyaudit,mr09,substitution15
    try:p=reader.chains(**cfg)
    except ValueError as exc:return dict(refused=str(exc)[:205])
    raw=reader.verified24(p)
    notes,tempo,ppq=d=keyaudit.decode(raw)
    clock=keyaudit.clock(tempo)
    ms=lambda a,b:round((clock(b)-clock(a))/960000,4)
    hands=p['fingering']['assignments']
    assert keyaudit.scan(*d)['passed']and ppq==960 and substitution15.verify(*d,hands)
    assert pan.keys(hands)==notes and mr09.verify(p,d)==p['mr09']['joined']
    doc=reader.performance(p)
    assert doc['midi']==pan.sha(raw)and doc['primary']==cfg['key']==p['key']
    assert all(z['primary']==p['key']for z in doc['events'])
    assert sorted((z['start'],z['stop'],z['pitch'],z['track'])for z in doc['contacts'])==notes
    assert not any(doc['summary']['physical'][k]for k in ('missing','unresolved_exact'))
    acts=[(r['start'],r['stop'],r['pitch'],r['kind'])for r in doc['contacts']if r['track']==2]
    sites=[mark(p,t['approach'],notes,clock,doc['contacts'])for t in p['cadential']['cadences']if t['kind']=='phrygian']
    pieces=[]
    for i,(s,l)in enumerate(zip(p['structure'],p['voicelines'],strict=True)):
        x=round(960*s['t']);y=round(960*(s['d']+s['t']))
        part=dict(i=i,x=x,y=y,action=l['action'],kind=l.get('type'),family=l.get('family'),
              rank=l.get('rank'),grip=s['voicing'],route=l.get('fork',{}).get('chosen'))
        for tag in ('continuation86','room92'):
            if l.get(tag):part[tag]=l[tag]
        played=sorted((a,b,m,k)for a,b,m,k in acts if x<=a<y)
        offsets=[(a-x,b-x,m,k)for a,b,m,k in played]
        part['contacts']=offsets
        short=[(a,b,m)for a,b,m,k in played if k=='practice']
        if len(short)==3 and short[0][2]==short[2][2]and 0<abs(short[0][2]-short[1][2])<=2:
            (a,u,m),(b,v,n),(c,w,q)=short
            other=[(r,l) for r,t,l,k in played if k in ('place','spread','division')and l not in (m,n)]
            skew=max([ms(a,r)for r,l in other if a<r<b]+[0])
            part['small']=dict(gaps=[ms(a,b),ms(b,c)],clear=round(ms(a,b)-skew,4),skew=skew,
                 after=ms(c,w),before=ms(x,a),interleaved=skew>22,
                 reset=ms(u,c),stagger=ms(u,b),other=sorted([ms(a,r),l]for r,l in other))
        pieces.append(part)
    return dict(midi=doc['midi'],n=len(notes),hands=hands,segments=pieces,tempo=tempo,sites=sites,
        score=pan.fp([p['expanded'],p['bass'],p['registration'],p['instrument'],p['meter'],p['key']]),
        marks=p['counterpoint']['required_motion'],ending=(p['round024'].get('performance54')or{}).get('ending'))
def path(v,k):return L/f'{v}-{k}.json.gz'
def capture(v,k,spec):
    req=check(k)
    data={};n=Counter()
    for label,c in req.items():
        p=measure(c)
        data[label]=p
        n['jobs']+=1;n['rejections']+='refused'in p
        for part in p.get('segments',()):
            if 'small'in part:n['bites']+=1;n['overlap']+=part['small']['interleaved']
            n['trigger']+='room92'in part
        if n['jobs']%48==0:print(v,k,n,flush=True)
    run.write(path(v,k),dict(cases=data,source=sha(Path(__file__)),panel=sha(D/'requests.json'),player=spec['after_sha256']))
    print(v,k,n,flush=True)
def load(v,k):
    blob=json.loads(gzip.decompress(path(v,k).read_bytes()))
    assert blob['player']==json.loads((D.parent/('round'+v)/'candidate.json').read_bytes())['after_sha256']
    assert blob['panel']==sha(D/'requests.json')and blob['source']==sha(Path(__file__))
    assert blob['cases'].keys()==check(k).keys()
    return blob['cases']
if __name__=='__main__':
    version=sys.argv[1];spec=run.init(version)
    import reader
    assert reader.chains is getattr(reader,'round'+version)
    for k in sys.argv[2:]:capture(version,k,spec)
