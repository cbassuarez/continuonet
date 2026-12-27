"""Use the same one-layer guard before prior ornament choice and after entry adapts."""
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import inspect45 as c
import pivot45
from trial import run


@contextmanager
def checked(report):
    import voice15
    native=voice15.Player.prepare
    def prepare(p,k,protect):
        native(p,k,protect)
        for j in (k,k+1):
            before=len(report)
            pivot45.lead_in(p.env,j,protect,report)
            if len(report)>before:report[-1]['prepared_at']=k
    with patch.object(voice15.Player,'prepare',prepare):yield


def audible(p):
    import reader
    from r024.ledger24 import fingerprint
    rows=p['fingering']['assignments']
    result=[]
    errors=[]
    for i,s in enumerate(p['voicelines']):
        if not s.get('prior'):continue
        rank,m=s['prior']
        at=round(960*p['structure'][i]['t'])
        grip=p['structure'][i]['voicing']
        exact=any(n['track']==2 and n['pitch']==m and n['tick']==at for n in rows)
        if grip[rank]!=m or not exact:
            errors.append(dict(slot=i,rank=rank,expected=m,heard=exact,grip=grip))
        result.append([i,rank,m])
    total=[]
    for r in p['round024']['details'].get('approaches',[]):
        if r['family']!='retained-seventh':continue
        i=r['slot']
        a,b=p['structure'][i:i+2]
        t=round(960*b['t'])
        m,=[x for x in a['voicing'] if x%12==b['b']%12]
        root=[n for n in rows if n['track']==2 and n['pitch']==m and n['tick']<t<n['end']]
        third=next(y for y in b['voicing'] if y%12==b['degrees'][3])
        starts=[n['tick']-t for n in rows if n['track']==2 and n['pitch']==third
                and n['tick']<=t+round(b['d']*960)//5<n['end']]
        total.append(dict(slot=i,held=bool(root),third_offset=starts))
    return dict(bindings=result,joins=total,bind_errors=errors)


def main():
    old=json.loads((c.D/'inspection.json').read_bytes())
    report=dict(seal=c.enter(),script=c.sha(Path(__file__).read_bytes()),pivot=c.sha(Path(pivot45.__file__).read_bytes()),
                source=c.sha((c.D/'inspection.json').read_bytes()),rows=[])
    assert old['seal']==report['seal']
    import reader
    chains=reader.chains
    for i in [41,44,47,77,10,14]:
        first=next(x['source'] for x in old['cases'] if x['index']==i)
        solved=[]
        def capture(*args,**kwargs):
            p=chains(*args,**kwargs)
            solved.append(p)
            return p
        with patch.object(pivot45,'earlier',checked),patch.object(reader,'chains',capture):
            row=run(i,first)
        row['delivered']=audible(solved[-1])
        print(i,row['mode'],row['same_clock'],row['same_lower'],row['net'],row['delivered'],flush=True)
        report['rows'].append(row)
        (c.D/'twice.json').write_text(json.dumps(report,indent=1)+'\n')


if __name__=='__main__':main()
