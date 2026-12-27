"""Capture delivered upper turns on two previously exposed ordinary panels."""
import hashlib,json,os,sys,statistics
from pathlib import Path
D=Path(__file__).resolve().parent
PRE=D.parents[1]
ROOT=PRE.parent
OUT=ROOT/'local/round059/shake'
def digest(x):
    return hashlib.sha256(x).hexdigest()
def jobs():
    for i,d in enumerate(json.loads((PRE/'round054/trials/panel.json').read_bytes())):
        yield f'054-{i:02}',d['jobs']['single']
    for i,d in enumerate(json.loads((PRE/'round059/transfer/panel.json').read_bytes())):
        yield f'059-{i:02}',dict(d['whole'],passes=1,style=d['styles'][0])

def capture(player,extra=False):
    assert __debug__ and sys.dont_write_bytecode
    OUT.mkdir(parents=True,exist_ok=True)
    os.chdir(player)
    sys.path.insert(0,str(player))
    import reader,keyaudit,mr09,substitution15
    seal=digest(player.with_suffix('.zip').read_bytes())
    data=dict(player=player.name,zip=seal,rows={})
    assert len(list(jobs()))==56
    sys.path.insert(0,str(D))
    from extra import cases
    for k,cfg in sorted(cases() if extra else jobs(),key=lambda x:x[1]['instrument']!='harpsichord'):
        row=data['rows'][k]=dict(config=cfg)
        try:
            p=reader.chains(**cfg)
        except (reader.NoReading,ValueError) as err:
            row['error']=str(err)[:160]
            continue
        raw=reader.verified54(p)
        row['midi']=digest(raw)
        notes,tempo,ppq=dec=keyaudit.decode(raw)
        fingers=p['fingering']['assignments']
        assert ppq==960 and row['midi']==p['round024']['sha256']
        assert keyaudit.scan(*dec)['passed'] and substitution15.verify(*dec,fingers)
        assert mr09.verify(p,dec)==p['mr09']['joined']
        assert sorted(notes)==sorted((round(960*r['on']),round(960*r['end']),r['m'],
                        0 if r['bass'] else 1 if r['hand']=='L' else 2) for r in p['actions'])
        fs={(r['tick'],r['pitch']):r['finger'] for r in fingers if r['track']==2}
        tm=keyaudit.clock(tempo)
        ms=lambda t:tm(t)/(1000*ppq)
        row.update(contacts=sorted(notes),all_fingers=[[r[f] for f in ('track','tick','end','pitch','finger')] for r in fingers],tempo=tempo,bass=[v for v in notes if v[3]!=2],registration=p['registration'],sites=[])
        for i,(s,l) in enumerate(zip(p['structure'],p['voicelines'],strict=True)):
            a,b=round(s['t']*ppq),round((s['t']+s['d'])*ppq)
            hits=sorted((t,u,m,fs[t,m]) for t,u,m,h in notes if h==2 and a<=t<b)
            if len(hits)<4:continue
            tags={key:l[key] for key in ('action','family','type','keys','onsets','rank','strikes','level','timing','prior','close07','clausula09','flow54','ending54','heard20') if key in l}
            row['sites'].append(dict(i=i,event=s['event'],end=i==len(p['structure'])-1,
                  t=ms(a),u=ms(b),hits=hits,ms=[(ms(t),ms(u)) for t,u,*_ in hits],line=tags))
            if cfg['instrument']=='harpsichord' and len(hits)>5:
                print(k,i,cfg['school'],l.get('family'),l.get('type'),l.get('keys'),l.get('onsets'),flush=True)
        assert reader.verified54(p)==raw
    (OUT/(player.name+('-extra' if extra else '')+'.json')).write_text(json.dumps(data,default=lambda x:x.tolist(),allow_nan=False))
if __name__=='__main__':capture(Path(sys.argv[1]).resolve(),'--extra' in sys.argv)
