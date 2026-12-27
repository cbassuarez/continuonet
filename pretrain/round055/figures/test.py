"""Two-sided gestures against unchanged light, omitted, cut and unavailable cases."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import json,os,sys
D=Path(__file__).resolve().parent
CASES=[
 ('F','3/4',74,'F3:53*3 | D3:6*3 | G2*3 | C3*3','F3*3',0),
 ('C','4/4',86,'F2:53*4 | D3:6*4 | G2:53*4','C3*4',0),
 ('G','3/4',81,'E3:6*3 | G2:53*3 | C3*3 | D3*3','G2*3',0),
 ('Dm','4/4',69,'D3*4 | Bb2:6*4 | D3:53*4 | A2:#*4','D3*4',1),
 ('Am','3/4',76,'A2:6*3 | C3:6*3 | D3*3 | E3:#*3','A2*3',0),
 ('C','4/4',72,'C3*4 | A2:6*4 | F2:6*4 | G2*4','C3*4',1)]
def main(player):
    pin=sha256(player.with_suffix('.zip').read_bytes()).hexdigest()
    assert pin==json.loads((D.parent/'compression.json').read_bytes())['after_sha256']
    sys.path.insert(0,str(player))
    os.chdir(player)
    import reader,substitution15,keyaudit
    def verified(q):
        midi=reader.verified55(q)
        ns,tempo,ppq=raw=keyaudit.decode(midi)
        assert keyaudit.scan(*raw)['passed'] and substitution15.verify(*raw,q['fingering']['assignments'])
        assert reader.performance(q)['midi']==sha256(midi).hexdigest()
        return ns,keyaudit.clock(tempo)
    def same(a,b):
        assert reader.verified55(a)==reader.verified55(b) and a['fingering']==b['fingering']
        assert a['round024'].get('join29')==b['round024'].get('join29')
    def trial(cfg,j,mode,base):
        p=reader.chains(**cfg,stroke=dict(mode='elide',bridge=mode,event=j))
        notes,clock=verified(p)
        t=p['round024']['performance54']
        assert t['reference']==base['round024']['sha256']
        row=dict(mode=mode,seed=cfg['seed'],instrument=cfg['instrument'],status=t['status'],sha256=p['round024']['sha256'])
        if t['status']=='declined':
            same(p,base)
            return dict(row,reason=t['attempts'] or ['no common position'])
        r=t['link']
        s,u=[next(s for s in p['structure'] if s['event']==i) for i in (j,j+1)]
        z=r['bar']
        assert r['kind']==mode and z==round(u['t']*960) and u['beat']==0 and s['b']!=u['b']
        assert any(t==z and h==0 and m==u['b'] for t,b,m,h in notes)
        host,x,m=r['host'],r['leftPitch'],r['m']
        a,b=r['left'],r['returned']
        assert m==s['voicing'][r['rank']]==u['voicing'][r['rank']]
        events={(t,n):v for t,v,n,h in notes if h==2}
        assert host<events[host,m]<a<z<b<events[b,m] and events[a,x]==r['off']
        assert row['sha256']!=t['reference']
        gap=(clock(b)-clock(events[a,x]))/960000
        if mode=='repeat':assert x==m and events[a,x]<z and gap>=49
        else:assert abs(x-m) in (1,2) and z<events[a,x]<b
        return dict(row,key=m,earlier=x,bar=z,pre_ms=(clock(z)-clock(a))/960000,
                    post_ms=(clock(b)-clock(z))/960000,gap_ms=gap)
    rows=[]
    for index,(key,meter,bpm,text,finish,j) in enumerate(CASES):
        for instrument in ('harpsichord','organ'):
            for k in range(3):
                cfg=dict(key=key,meter=meter,instrument=instrument,text=text,finish=finish,
                         seed=55500+10*index+k,school='continuo',bpm=bpm,timing='micro',passes=1)
                base=reader.chains(**cfg,ending='plain')
                verified(base)
                for mode in ('repeat','neighbor'):
                    rows.append(dict(trial(cfg,j,mode,base),case=index))
    cfg=dict(text='C3:53*3 | A2:6*3 | D3*3 | G2*3',meter='3/4',key='C',seed=55104,passes=1,
             finish='C3:53*3',instrument='harpsichord',timing='micro',school='continuo',bpm=74)
    controls={}
    for label,extra in [('positive',{}),('first',dict(rh_options=dict(omit=[0]))),
            ('second',dict(rh_options=dict(omit=[1]))),('off',dict(florid=0)),('cut',dict(continuation=dict(keep=1)))]:
        c=dict(cfg,**extra)
        base=reader.chains(**c,ending='plain')
        verified(base)
        controls[label]=[trial(c,0,m,base) for m in ('repeat','neighbor')]
        assert all(r['status']==('played' if not extra else 'declined') for r in controls[label])
    try:reader.chains(**cfg,stroke=dict(mode='elide',event=0,bridge='neighbor',count=3))
    except ValueError as e:assert 'two figures' in str(e)
    else:raise AssertionError('three-figure link accepted')
    counts=Counter(r['mode']+' '+r['status'] for r in rows)
    print(counts)
    out=dict(archive=pin,base=len(rows)//2,requests=len(rows),counts=counts,controls=controls,rows=rows)
    (D/'results.json').write_text(json.dumps(out,indent=1)+'\n')
if __name__=='__main__':main(Path(sys.argv[1]).resolve())
