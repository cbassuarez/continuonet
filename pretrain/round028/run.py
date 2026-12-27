"""Decode every arm independently. Run with the unpacked archive as the import root."""
from pathlib import Path
from hashlib import sha256
import json,os,sys,time
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from exercises import digest,ROOT

lock=json.loads((HERE/'frozen.json').read_bytes())
out=ROOT/'local/round028'
player=Path(sys.argv[1]).resolve()
arm=sys.argv[2]
assert arm in ('ordinary','marked','reserved')
assert (arm=='reserved')==(player.parent.name=='round028')
manifest,=player.glob('r0*/manifest.json')
meta=json.loads(manifest.read_bytes())
assert all(sha256((player/k).read_bytes()).hexdigest()==v for k,v in meta['files'].items())
if arm=='reserved':
    assert meta['files']['r028/ground28.py']==lock['module']
    assert meta['files']['r028/hand/hand28.py']==lock['hand']
else:
    assert meta['sha256'].startswith('649a11f52f6e')
os.chdir(player)
sys.path.insert(0,str(player))
import reader,keyaudit,legacy06,substitution15,record

def play(item):
    cfg=item['cfg']
    degree=item['degree']
    notes=[k for k in cfg['text'].split() if k!='|']
    indices=[len(notes)*j-1 for j in range(1,cfg['passes']+1)]
    kw={} if arm!='marked' else dict(study=dict(mode='cadence',landings={j:degree for j in indices}))
    t=time.monotonic()
    try:
        p=reader.chains(**cfg,**kw)
    except reader.NoReading as exc:
        return dict(declined=[r.get('stage') for r in exc.args[1]])
    elapsed=time.monotonic()-t
    info=p['round024']
    midi=reader.verified24(p)
    decoded=keyaudit.decode(midi)
    actions,tempo,ppq=decoded
    witness=p['fingering']['assignments']
    assert ppq==960 and substitution15.verify(*decoded,witness)
    assert keyaudit.scan(*decoded)['passed']
    assert p['key']==cfg['key'] and p['seed']==cfg['seed']
    assert not p['counterpoint']['unprepared'] and not p['counterpoint']['parallels']
    data=reader.performance(p)
    assert data['midi']==sha256(midi).hexdigest()
    timeof=record.clock(p)[1]
    result=dict(midi=data['midi'],seconds=round(elapsed,5),fixed=digest([
        p[k] for k in ('bass','expanded','key','seed','registration','instrument')]+[tempo,ppq]),
        left=digest([n for n in actions if n[-1]!=2]),
        guides=[],details={k:info[k] for k in ('ground28','hand28','recovered28') if k in info})
    slots=p['structure']
    last=len(notes)*cfg['passes']
    def sounds(a,b):
        return [(t,u,m) for t,u,m,h in actions if h==2 and t<b and u>a]
    result['finish']=None
    if cfg.get('finish'):
        when=round(slots[last]['t']*ppq)
        result['finish']=digest(sounds(when,round(p['length']*ppq)))
    for j in indices:
        a,b=slots[j-1:j+1]
        assert a['event']==j-1 and b['event']==j
        home={'Cm':0,'Am':9,'Dm':2,'Fm':5,'Bm':11}[p['key']]
        root=(home+7)%12
        start,join,end=(round(x*ppq) for x in [a['t'],b['t'],b['t']+b['d']])
        assert a['b']-b['b']==1 and b['b']%12==root
        assert any(t==join and m==b['b'] and h==0 for t,u,m,h in actions)
        steps={0:0,5:-1 if degree=='V' else -2,10:-3}
        assert b['degrees'][3]==(root+5+steps[5])%12
        src,dst=a['voicing'],b['voicing']
        assert len(src)==3 and {(m-root)%12 for m in src}==steps.keys()
        desired=tuple(m+steps[(m-root)%12] for m in src)
        before,after=sounds(start,join),sounds(join,end)
        def cover(rows,k,x,y):
            return sum(min(y,u)-max(t,x) for t,u,m in rows if m==k)/(y-x)
        held=next(m for m in src if m%12==root)
        ties=[(t,u) for t,u,m in before if m==held and t<join<u]
        entry={(m-root)%12 for t,u,m in after if t<=join+(end-join)//5<u}
        errors=[]
        if tuple(dst)!=desired:
            errors.append('motion')
        if len(ties)!=1:
            errors.append('tie')
        if 5+steps[5] not in entry or 2==len(entry&{3,4}):
            errors.append('third')
        if any(cover(before,m,start,join)<.2 or cover(after,k,join,end)<.2
               for m,k in zip(src,desired) if m!=held):
            errors.append('duration')
        later=[(t,m) for t,u,m in before if t>=start and
               timeof(t/ppq)-timeof(a['t'])>=.15]
        if not errors:
            assert all(any(n==k and t<end and u>join for t,u,n in after) for k in desired)
        result['guides'].append(dict(index=j,start=start,join=join,src=src,dst=dst,ties=ties,
            issues=errors,late=later,frames=len(before),down=round(timeof(b['t']),6),
            earlier=digest([n for n in actions if n[0]<start]),
            prior_keys=digest([n for n in witness if n['tick']<start or n['track']!=2]),
            earlier_grips=digest(slots[:j-1]),before=digest(before)))
    return result

for name in ['pilot','test']:
    results=[]
    for j,item in enumerate(lock[name]):
        try:
            results.append(play(item))
        except Exception:
            print('Exception at',j,item,flush=True)
            raise
        if (j+1)%16==0:
            print(name,arm,j+1,flush=True)
    rec=dict(model=player.name,requests=digest(lock[name]),rows=results)
    (out/(name+'-'+arm+'.json')).write_text(json.dumps(rec,sort_keys=True)+'\n')
