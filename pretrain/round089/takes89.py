"""Ordinary hand and cadence examples, no override of the shared player's choices."""
from pathlib import Path
from hashlib import sha256
import json,sys
D=Path(__file__).resolve().parent;PRE=D.parent
sys.path[:0]=[str(PRE/'round080'),str(PRE)]
from panel80 import probes,run,pan,KEYS
def reading(p):
    import record,acoustics11
    sec=record.clock(p)[1]
    return dict(bass=[sec(t)for m,t,*_ in p['bass']],length=sec(p['length']),
        notes=[[n['m'],sec(n['on']),sec(n['end']),int(rank)]
               for n,rank in zip(p['actions'],acoustics11.registered(p),strict=True)])
L=PRE.parent/'local'/D.name
def scores():
    for degree,sign,label in [('V','n','major'),('v','','minor')]:
        yield 'trill-'+label,degree,dict(style='air',florid=1,closing='key',school='continuo',
            instrument='harpsichord',passes=1,timing='micro',bpm=80,seed=71102,meter=4,key='Cm',
            text=f'C3*2 F2:6*2 | Ab2:6*2 G2:85{sign}3*2')
    labels={807014:'keep',807066:'hold',807078:'quick',807171:'twice',808101:'octave',
            808170:'suspension',808190:'direct'}
    for group in ('stop','controls'):
        for name,quality,c in probes(group):
            if c['seed']not in labels:continue
            suffix={'V':'-major','v':'-minor','written':''}[quality]
            yield labels[c['seed']]+suffix,(quality if suffix else None),dict(c,style='air',florid=1,closing='key')
def save(p,data):
    p.write_text(json.dumps(data,indent=1,allow_nan=False,default=lambda x:x.item())+'\n')
def generate(v):
    spec=run.init(v)
    import reader,keyaudit,mr09,substitution15
    assert reader.chains is getattr(reader,'round'+v)
    out=L/('takes-'+spec['source']);out.mkdir(exist_ok=True)
    bank=dict(checkpoint=spec['checkpoint'],takes={})
    report=dict(checkpoint=spec['checkpoint'],cases={},matched=[])
    for name,degree,cfg in scores():
        assert not {'study','ending','stroke','remember','upper','pince','projection','repeat'}&cfg.keys()
        tag='source-r089-'+name
        p=reader.chains(**cfg);raw=reader.verified24(p)
        dec=keyaudit.decode(raw)
        rows=p['fingering']['assignments']
        assert keyaudit.scan(*dec)['passed'] and substitution15.verify(*dec,rows)
        assert mr09.verify(p,dec)==p['mr09']['joined']
        assert dec[0]==pan.keys(rows)
        data=reader.performance(p)
        assert data['midi']==sha256(raw).hexdigest()
        take=reading(p);take['rounds']=1
        tr=p['round024'];e=tr.get('performance54',{}).get('ending')
        last=p['structure'][-1]
        cut=round(last['t']*960)
        if degree:
            assert last['b']%12==KEYS[cfg['key']][-1]
            assert (last['degrees'][3]-last['b'])%12==(4 if degree=='V'else 3)
            assert any(x==cut and m==last['b'] and h==0 for x,y,m,h in dec[0])
        turns=[dict(slot=i,**l['continuation86'])for i,l in enumerate(p['voicelines'])if l.get('continuation86')]
        for l in turns:
            m=l['pitch'];cutoff=round(p['structure'][l['slot']]['t']*960)
            # Phrase timing can move a scheduled lift or return after the hand proposal.
            slot=p['structure'][l['slot']]
            lasttick=round((slot['t']+slot['d'])*960)
            contacts=[(a,b)for a,b,n,h in dec[0]if n==m and h==2 and a<lasttick and b>cutoff]
            assert l['returns']and len(contacts)==1+len(l['returns'])
            assert contacts[0][0]<cutoff<contacts[0][1]
            clock=keyaudit.clock(dec[1])
            gaps=[round((clock(a)-clock(u))/960000,3)for (_,u),(a,_)in zip(contacts,contacts[1:])]
            assert min(gaps)>=49.99
            l['heard']=contacts;l['gaps_ms']=gaps
        if v=='089'and name.split('-')[0]in('hold','quick','twice','octave','suspension','direct'):
            assert turns
        if v=='089'and name=='keep-major':assert any(l.get('withdrawn88') for l in p['voicelines'])
        seam=round(p['structure'][2]['t']*960)
        movement=sorted([a,b,m]for a,b,m,h in dec[0]if h==2 and a>=seam and a<cut)
        step=any(a<cut and b==cut and h==2 and (m-last['b'])%12==10 and
            any(x==cut and k==m+2 and t==2 for x,y,k,t in dec[0])for a,b,m,h in dec[0])
        doubled=sorted({m for a,b,m,h in dec[0]if h==2 and b>seam and a<cut and
            (m-p['structure'][2]['b'])%12==0})
        record=dict(ordinary=True,turns=turns,movement=movement,step=step,doubled=doubled,degree=degree,seed=cfg['seed'],sha256=data['midi'],
           events=len(take['bass']),contacts=len(take['notes']),instrument=cfg['instrument'],at=take['bass'][-1],
           seconds=take['length'],label=name,ending=e,grip=last['voicing'],mode=(e or{}).get('mode','plain'),
           previous=pan.fp([n for n in rows if n['track']!=2 or n['tick']<cut]),
           lower=pan.fp([n for n in rows if n['track']!=2]),clock=pan.fp(dec[1]),
           preparation=tr.get('arrival24',{}).get('preparation77'),
           attacks=sorted([m,a-cut,b-cut]for a,b,m,h in dec[0]if a>=cut and h==2))
        print(name,record['mode'],record['contacts'],data['midi'][:9],flush=True)
        (out/(tag+'.mid')).write_bytes(raw)
        report['cases'][tag]=record
        bank['takes'][tag]=dict(config=cfg,take=take)
    assert len(bank['takes'])==13
    save(out/'source.json',bank)
    save(D/('before.json' if v=='079'else 'takes.json'),report)
if __name__=='__main__':generate(sys.argv[1])
